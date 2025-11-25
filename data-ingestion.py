import random
from datetime import datetime, timedelta, timezone, date
from faker import Faker
import psycopg2
from psycopg2.extras import execute_values

# ------------------ DB CONFIG ------------------
DB_NAME = "oilfy_copy"
DB_USER = "postgres"
DB_PASS = "123456"
DB_HOST = "localhost"
DB_PORT = "5432"
# ------------------------------------------------

fake = Faker()

def now():
    return datetime.now(timezone.utc)

def pick(xs):
    return random.choice(xs) if xs else None

def pick_many(xs, k=1):
    if not xs:
        return []
    return random.sample(xs, min(k, len(xs)))

def insert_values_returning_ids(cur, sql_prefix, rows, returning_cols=("id",)):
    """
    Insert many rows with execute_values and return list of IDs (or tuple of returning cols).
    sql_prefix example: 'INSERT INTO public.role (name, role_id, "createdAt", "updatedAt") VALUES %s RETURNING id'
    """
    if not rows:
        return []
    execute_values(cur, sql_prefix, rows)
    ret = cur.fetchall()
    if len(returning_cols) == 1:
        return [r[0] for r in ret]
    return [tuple(r) for r in ret]

def main():
    conn = psycopg2.connect(
        dbname=DB_NAME, user=DB_USER, password=DB_PASS, host=DB_HOST, port=DB_PORT
    )
    conn.autocommit = False
    cur = conn.cursor()

    try:
        # ------------------ COUNTS ------------------
        N_ROLES       = 5
        N_USERS       = 50
        N_RESTAURANTS = 20
        N_BRANCHES    = 50
        N_LOCATIONS   = 60
        N_COMPANIES   = 10
        N_OIL_POSTS   = 30
        N_ORDERS      = 25
        N_TRIPS       = 20
        N_DRIVER_SCH  = 1100
        N_ATTACHMENTS = 30
        N_BIDS        = 20
        N_BID_REQ     = 25
        N_NOTIFS      = 40
        N_SESSIONS    = 30
        N_OTPS        = 30
        N_RECEIPTS    = 20
        N_VEHICLES    = 15
        N_KPI         = 15
        N_LOGS        = 50
        # -----------------------------------------------------------

        # ============ ROLES ============
        role_rows = []
        used_role_ids = set()
        while len(role_rows) < N_ROLES:
            rid = random.randint(1, 9999)
            if rid in used_role_ids:
                continue
            used_role_ids.add(rid)
            role_rows.append((
                fake.job()[:255],  # name
                rid,               # role_id (business key)
                now(),
                now(),
            ))
        _ = insert_values_returning_ids(
            cur,
            'INSERT INTO public.role (name, role_id, "createdAt", "updatedAt") VALUES %s RETURNING id;',
            role_rows
        )
        cur.execute('SELECT id, role_id FROM public.role;')
        role_pairs = cur.fetchall()
        role_id_values = [rp[1] for rp in role_pairs]  # for user.role_id (FK to role.role_id)

        # ============ USERS ============
        user_rows = []
        for _ in range(N_USERS):
            created = now() - timedelta(days=random.randint(0, 180))
            updated = created + timedelta(days=random.randint(0, 30))
            user_rows.append((
                fake.password(length=12),
                fake.name()[:255],
                fake.unique.email()[:255],
                fake.msisdn()[:255],
                fake.image_url()[:800],
                random.choice(["local", "google", "apple", "firebase"]),
                random.randint(0, 2),             # status NOT NULL
                pick(role_id_values),              # role_id -> role(role_id)
                created,
                updated,
                None,                              # company_id
                None,                              # created_by
                fake.user_name()[:255],            # username
                None,                              # branch_restaurant_id -> restaurant.id
                fake.msisdn()[:255],               # whatsapp
                fake.bothify(text="DL########")[:255],
                fake.bothify(text="IQ########")[:255],
                None                               # migrated_at
            ))
        user_ids = insert_values_returning_ids(
            cur,
            'INSERT INTO public."user" (password, name, email_address, phone_number, profile_pic_url, provider, status, role_id, "createdAt", "updatedAt", company_id, created_by, username, branch_restaurant_id, whatsapp, driving_license, iqama, migrated_at) VALUES %s RETURNING id;',
            user_rows
        )
        cur.execute('SELECT id FROM public."user";')
        user_id_pool = [r[0] for r in cur.fetchall()]

        # ============ RESTAURANTS ============
        rest_rows = []
        for _ in range(N_RESTAURANTS):
            t = now()
            rest_rows.append((
                random.randint(1, 20),  # number_of_branches
                t, t,
                pick(user_id_pool),      # user_id
                pick(user_id_pool),      # restaurant_id -> user.id
                fake.company()[:255],    # name
                None,                    # migrated_at
                fake.bothify(text="VAT########")[:255],
                fake.bothify(text="TIN########")[:255],
                fake.email()[:255],
                fake.msisdn()[:255],
                random.choice(['Fast Food','Casual Dining','Fine Dining','Cafe','Buffet','Food Truck','Pizzeria','Bakery'])[:100]
            ))
        restaurant_ids = insert_values_returning_ids(
            cur,
            'INSERT INTO public.restaurant (number_of_branches, "createdAt", "updatedAt", user_id, restaurant_id, name, migrated_at, vat, tin, zatca_email, zatca_phone, category) VALUES %s RETURNING id;',
            rest_rows
        )

        # ============ BRANCHES ============
        branch_rows = []
        used_codes = set()
        for _ in range(N_BRANCHES):
            # unique code
            code = None
            while not code or code in used_codes:
                code = fake.bothify(text="BR-####")[:255]
            used_codes.add(code)
            t = now()
            branch_rows.append((
                fake.company()[:255],         # name
                t, t,
                pick(user_id_pool),            # created_by -> user.id
                pick(restaurant_ids),          # restaurant_id -> restaurant.id
                pick(user_id_pool),            # admin_id -> user.id
                None,                          # migrated_at
                code,                          # code
                random.choice(['Riyadh','Makkah','Madinah','Qassim','Eastern Province','Asir','Tabuk','Hail','Northern Borders','Jizan','Najran','Al-Baha','Al-Jawf'])[:100]
            ))
        branch_ids = insert_values_returning_ids(
            cur,
            'INSERT INTO public.branch (name, "createdAt", "updatedAt", created_by, restaurant_id, admin_id, migrated_at, code, region) VALUES %s RETURNING id;',
            branch_rows
        )

        # ============ LOCATIONS ============
        location_rows = []
        for _ in range(N_LOCATIONS):
            t = now()
            location_rows.append((
                str(fake.latitude())[:255],
                str(fake.longitude())[:255],
                fake.street_address()[:255],
                t, t,
                pick(user_id_pool),      # user_id
                pick(restaurant_ids),    # restaurant_id
                pick(branch_ids),        # branch_id
                None                     # migrated_at
            ))
        location_ids = insert_values_returning_ids(
            cur,
            'INSERT INTO public.location (lat, long, nearby, "createdAt", "updatedAt", user_id, restaurant_id, branch_id, migrated_at) VALUES %s RETURNING id;',
            location_rows
        )

        # ============ COMPANIES ============
        company_rows = []
        for _ in range(N_COMPANIES):
            t = now()
            company_rows.append((
                fake.bothify(text="CR########")[:255],
                random.choice(["Recycler","RestaurantGroup","Logistics","Supplier"])[:255],
                fake.address().replace("\n", ", ")[:255],
                fake.city()[:255],
                fake.bothify(text="VAT########")[:255],
                fake.bothify(text="MUNI####")[:255],
                fake.bothify(text="MAWANI####")[:255],
                t, t,
                pick(user_id_pool),     # user_id
                fake.company()[:255],   # name
                pick(location_ids),     # location_id
                None                    # migrated_at
            ))
        company_ids = insert_values_returning_ids(
            cur,
            'INSERT INTO public.company (cr_number, type, address, hq_location, vat_number, municipality_license, mawani_license, "createdAt", "updatedAt", user_id, name, location_id, migrated_at) VALUES %s RETURNING id;',
            company_rows
        )

        # Update subset of users with company/created_by/branch_restaurant_id
        for uid in pick_many(user_id_pool, k=max(1, len(user_id_pool)//3)):
            cur.execute('UPDATE public."user" SET company_id=%s WHERE id=%s;', (pick(company_ids), uid))
        for uid in pick_many(user_id_pool, k=max(1, len(user_id_pool)//5)):
            cur.execute('UPDATE public."user" SET created_by=%s WHERE id=%s;', (pick(user_id_pool), uid))
        for uid in pick_many(user_id_pool, k=max(1, len(user_id_pool)//5)):
            cur.execute('UPDATE public."user" SET branch_restaurant_id=%s WHERE id=%s;', (pick(restaurant_ids), uid))

        # ============ OIL POSTS ============
        oil_post_rows = []
        weekdays = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
        for _ in range(N_OIL_POSTS):
            created = now() - timedelta(days=random.randint(0, 60))
            updated = created + timedelta(days=random.randint(0, 15))
            start = created + timedelta(days=random.randint(0, 20))
            end   = start + timedelta(days=random.randint(1, 10))
            days_arr = pick_many(weekdays, k=random.randint(1,4))
            next_pick = end + timedelta(days=random.randint(3, 14))
            oil_post_rows.append((
                f"{random.randint(10, 200)} Litres",   # approx_oil_to_collect (varchar)
                start,
                end,
                created,
                updated,
                pick(restaurant_ids),                   # restaurant_id
                pick(user_id_pool),                     # created_by_id
                fake.sentence(nb_words=6)[:255],        # comments
                random.choice(["PENDING","ACCEPTED","REJECTED"])[:255],
                random.choice(["Morning","Afternoon","Evening"])[:255],  # slot
                days_arr,                                # days text[]
                random.choice([True, False]),            # all_branches
                pick(user_id_pool),                      # company_admin_id
                pick(company_ids),                       # company_id
                pick(branch_ids),                        # branch_id
                random.randint(7, 45),                   # days_between_pickups
                None,                                    # migrated_at
                next_pick                                # next_pickup_date
            ))
        oil_post_ids = insert_values_returning_ids(
            cur,
            'INSERT INTO public.oil_post (approx_oil_to_collect, schedule_start_date, schedule_end_date, "createdAt", "updatedAt", restaurant_id, created_by_id, comments, status, slot, days, all_branches, company_admin_id, company_id, branch_id, days_between_pickups, migrated_at, next_pickup_date) VALUES %s RETURNING id;',
            oil_post_rows
        )

        # ============ ORDERS ============
        order_rows = []
        for _ in range(N_ORDERS):
            created = now() - timedelta(days=random.randint(0, 90))
            updated = created + timedelta(days=random.randint(0, 30))
            start = created + timedelta(days=random.randint(0, 20))
            end = start + timedelta(days=random.randint(7, 90))
            order_rows.append((
                start,
                end,
                f"{random.randint(1, 20)} cans",
                random.randint(1, 7),                # visits_per_week
                created, updated,
                pick(user_id_pool),                  # user_id
                pick(company_ids),                   # company_id
                pick(restaurant_ids),                # restaurant_id
                pick(oil_post_ids),                  # oil_post_id
                random.choice(["Morning","Afternoon","Evening"])[:255],
                random.choice(["PENDING","ACTIVE","SUSPENDED","COMPLETED"])[:255],
                pick(branch_ids)                     # branch_id
            ))
        order_ids = insert_values_returning_ids(
            cur,
            'INSERT INTO public."order" (contract_start_date, contract_end_date, capacity, visits_per_week, "createdAt", "updatedAt", user_id, company_id, restaurant_id, oil_post_id, slot, status, branch_id) VALUES %s RETURNING id;',
            order_rows
        )

        # ============ TRIPS ============
        trip_rows = []
        for _ in range(N_TRIPS):
            t1 = now() - timedelta(days=random.randint(0, 30))
            t2 = t1 + timedelta(hours=random.randint(1, 48))
            trip_rows.append((
                str(random.randint(1, 12)),         # total_pickups (varchar)
                str(random.randint(1, 50)),         # total_oil_cans (varchar)
                f"{random.randint(50, 500)} Litres",
                fake.name()[:255],
                fake.bothify(text="SIG########")[:255],
                random.choice(["COMPLETE","IN_PROGRESS","CANCELLED"])[:255],
                t1, t2,
                pick(user_id_pool)                   # driver_id
            ))
        trip_ids = insert_values_returning_ids(
            cur,
            'INSERT INTO public.trip (total_pickups, total_oil_cans, oil_collected, manager_name, signature, status, "createdAt", "updatedAt", driver_id) VALUES %s RETURNING id;',
            trip_rows
        )

        # ============ DRIVER SCHEDULE ============
        sch_rows = []
        for _ in range(N_DRIVER_SCH):
            t1 = now() - timedelta(days=random.randint(0, 20))
            t2 = t1 + timedelta(hours=random.randint(1, 48))
            sch_rows.append((
                random.choice([True, False]),            # to_be_tested
                f"{random.randint(50, 400)} Litres",     # expected_volume (varchar)
                f"{random.randint(10, 400)} Litres",     # oil_collected (varchar)
                fake.bothify(text="SIG########")[:255],
                random.choice(["SCHEDULED","DONE","CANCELLED","MISSED"])[:255],
                t1, t2,
                pick(user_id_pool),                      # user_id (driver)
                pick(order_ids),                         # order_id
                fake.date_between_dates(date_start=date(2022, 1, 1), date_end=date.today()).isoformat(), # date (varchar)
                random.choice(["08:00","10:00","14:00","18:00"]),
                fake.name()[:255],                       # manager_name
                pick(branch_ids),                        # branch_id
                pick(trip_ids),                          # trip_id
                random.choice([True, False]),            # collected_oil_sample
                random.randint(0, 1),                    # is_urgent (int)
                None,                                    # migrated_at
                None,                                    # next_pickup_date
                pick(oil_post_ids)                       # oil_post_id
            ))
        schedule_ids = insert_values_returning_ids(
            cur,
            'INSERT INTO public.driver_schedule (to_be_tested, expected_volume, oil_collected, signature, status, "createdAt", "updatedAt", user_id, order_id, date, "time", manager_name, branch_id, trip_id, collected_oil_sample, is_urgent, migrated_at, next_pickup_date, oil_post_id) VALUES %s RETURNING id;',
            sch_rows
        )

        # ============ ATTACHMENTS ============
        att_rows = []
        for _ in range(N_ATTACHMENTS):
            t = now()
            att_rows.append((
                random.choice(["photo","signature","invoice","other"])[:255],
                fake.file_name(category=None, extension=None)[:255],
                fake.image_url()[:255],
                t, t,
                pick(user_id_pool),
                pick(schedule_ids),
                pick(trip_ids),
                None,  # invoice_id
                None,  # verification_log_id
                None   # sample_test_id
            ))
        _ = insert_values_returning_ids(
            cur,
            'INSERT INTO public.attachment (attachment_type, file_name, url, "createdAt", "updatedAt", user_id, schedule_id, trip_id, invoice_id, verification_log_id, sample_test_id) VALUES %s RETURNING id;',
            att_rows
        )

        # ============ BIDS ============
        bid_rows = []
        for _ in range(N_BIDS):
            created = now() - timedelta(days=random.randint(0, 30))
            updated = created + timedelta(days=random.randint(0, 10))
            start = created + timedelta(days=random.randint(0, 7))
            end = start + timedelta(days=random.randint(1, 14))
            bid_rows.append((
                float(random.randint(20, 500)),  # approx_oil_to_collect (double precision)
                start, end,
                created, updated,
                pick(user_id_pool)
            ))
        _ = insert_values_returning_ids(
            cur,
            'INSERT INTO public.bid (approx_oil_to_collect, schedule_start_date, schedule_end_date, "createdAt", "updatedAt", user_id) VALUES %s RETURNING id;',
            bid_rows
        )

        # ============ BID REQUESTS ============
        bid_req_rows = []
        for _ in range(N_BID_REQ):
            t1 = now() - timedelta(days=random.randint(0, 20))
            t2 = t1 + timedelta(days=random.randint(0, 5))
            bid_req_rows.append((
                t1, t2,
                f"SAR {random.randint(100, 2000)}",   # price as varchar
                fake.sentence(nb_words=6)[:255],      # comments
                pick(user_id_pool),                   # created_by_id
                pick(oil_post_ids),                   # oil_post_id
                random.choice(["PENDING","APPROVED","REJECTED"])[:255],
                None                                  # migrated_at
            ))
        _ = insert_values_returning_ids(
            cur,
            'INSERT INTO public.bid_request ("createdAt", "updatedAt", price, comments, created_by_id, oil_post_id, status, migrated_at) VALUES %s RETURNING id;',
            bid_req_rows
        )

        # ============ NOTIFICATIONS ============
        notif_rows = []
        for _ in range(N_NOTIFS):
            t = now()
            sender = pick(user_id_pool)
            receiver = pick([u for u in user_id_pool if u != sender]) or sender
            notif_rows.append((
                random.choice([True, False]),
                fake.sentence(nb_words=8)[:255],
                random.choice(["INFO","ALERT","WARNING","SYSTEM"])[:255],
                t, t,
                sender,
                receiver,
                None, None, None, None, None, None, None  # oil_post_id, bid_request_id, sample_test_id, verification_log_id, driver_schedule_id, trip_id, branch_id
            ))
        _ = insert_values_returning_ids(
            cur,
            'INSERT INTO public.notification (is_read, text, type, "createdAt", "updatedAt", sender_id, receiver_id, oil_post_id, bid_request_id, sample_test_id, verification_log_id, driver_schedule_id, trip_id, branch_id) VALUES %s RETURNING id;',
            notif_rows
        )

        # ============ SESSIONS ============
        sess_rows = []
        for _ in range(N_SESSIONS):
            t = now()
            sess_rows.append((
                fake.sha256(),
                fake.sha1(),
                t, t,
                pick(user_id_pool)
            ))
        _ = insert_values_returning_ids(
            cur,
            'INSERT INTO public.session (jwt_token, firebase_token, "createdAt", "updatedAt", user_id) VALUES %s RETURNING id;',
            sess_rows
        )

        # ============ OTPS ============
        otp_rows = []
        for _ in range(N_OTPS):
            t = now()
            otp_rows.append((
                str(random.randint(100000, 999999)),
                t + timedelta(minutes=10),
                t + timedelta(minutes=random.randint(0, 5)),  # resend_count is timestamptz in schema
                t, t,
                pick(user_id_pool)
            ))
        _ = insert_values_returning_ids(
            cur,
            'INSERT INTO public.otp ("OTP", expiry, resend_count, "createdAt", "updatedAt", user_id) VALUES %s RETURNING id;',
            otp_rows
        )

        # ============ RECEIPTS ============
        receipt_rows = []
        for _ in range(N_RECEIPTS):
            t = now()
            receipt_rows.append((
                t, t,
                pick(order_ids)
            ))
        _ = insert_values_returning_ids(
            cur,
            'INSERT INTO public.receipt ("createdAt", "updatedAt", order_id) VALUES %s RETURNING id;',
            receipt_rows
        )

        # ============ VEHICLES ============
        vehicle_rows = []
        for _ in range(N_VEHICLES):
            t = now()
            vehicle_rows.append((
                random.choice(["Truck","Van","Pickup","Tanker"])[:255],
                fake.bothify(text="ABC-####")[:255],
                t, t,
                pick(user_id_pool),
                fake.bothify(text="REG########")[:255],
                False  # is_migrated
            ))
        _ = insert_values_returning_ids(
            cur,
            'INSERT INTO public.vehicle (type, license_plate, "createdAt", "updatedAt", user_id, registration, is_migrated) VALUES %s RETURNING id;',
            vehicle_rows
        )

        # ============ KPI ============
        kpi_rows = []
        for _ in range(N_KPI):
            t = now()
            kpi_rows.append((
                random.choice([True, False]),
                random.randint(0, 200),   # driver_total_pickups
                random.randint(0, 5000),  # driver_total_oil_collected
                random.randint(0, 300),   # total_restaurants
                random.randint(0, 1000),  # total_branches
                random.randint(0, 300),   # total_collectors
                t, t,
                pick(user_id_pool)        # driver_id
            ))
        _ = insert_values_returning_ids(
            cur,
            'INSERT INTO public.kpi (single_kpi, driver_total_pickups, driver_total_oil_collected, total_restaurants, total_branches, total_collectors, "createdAt", "updatedAt", driver_id) VALUES %s RETURNING id;',
            kpi_rows
        )

        # ============ LOGS ============
        log_rows = []
        methods = ["GET","POST","PUT","PATCH","DELETE"]
        for _ in range(N_LOGS):
            t1 = now() - timedelta(days=random.randint(0, 15))
            t2 = t1 + timedelta(minutes=random.randint(0, 300))
            log_rows.append((
                random.choice(["INFO","ERROR","WARN","DEBUG"])[:255],
                f"/api/{fake.word()}"[:255],
                fake.text(max_nb_chars=180)[:5000] if random.random() < 0.8 else None,  # reason can be NULL
                random.choice(methods)[:255],
                t1, t2,
                pick(user_id_pool)
            ))
        _ = insert_values_returning_ids(
            cur,
            'INSERT INTO public.log (type, endpoint, reason, method, "createdAt", "updatedAt", user_id) VALUES %s RETURNING id;',
            log_rows
        )

        conn.commit()
        print("Seed completed ✅")
        print(f"users={len(user_ids)} restaurants={len(restaurant_ids)} branches={len(branch_ids)} locations={len(location_ids)} companies={len(company_ids)}")
        print(f"oil_posts={len(oil_post_ids)} orders={len(order_ids)} trips={len(trip_ids)} schedules={len(schedule_ids)}")

    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()

if __name__ == "__main__":
    main()
