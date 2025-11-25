from datetime import date, datetime, timedelta
import calendar
import random
import psycopg2
from psycopg2.extras import execute_values
from faker import Faker

# ------------------ DB CONFIG ------------------
DB_NAME = "oilfy_copy"
DB_USER = "postgres"
DB_PASS = "123456"
DB_HOST = "localhost"
DB_PORT = "5432"
# ------------------------------------------------

conn = psycopg2.connect(
    dbname=DB_NAME, user=DB_USER, password=DB_PASS, host=DB_HOST, port=DB_PORT
)
conn.autocommit = False
cur = conn.cursor()
fake = Faker()

def pick(xs):
    return random.choice(xs) if xs else None

def insert_values_returning_ids(cur, sql_prefix, rows, returning_cols=("id",)):
    """
    Insert many rows with execute_values and return list of IDs (or tuple of returning cols).
    sql_prefix example:
      'INSERT INTO public.role (name, role_id, "createdAt", "updatedAt")
       VALUES %s RETURNING id, role_id'
    """
    if not rows:
        return []
    execute_values(cur, sql_prefix, rows)
    ret = cur.fetchall()
    if len(returning_cols) == 1:
        return [r[0] for r in ret]
    return [tuple(r) for r in ret]

START_DATE = date(2024, 1, 1)
END_DATE   = date(2025, 9, 5)  # inclusive end bound

# --- helpers ---
def month_start(d: date) -> date:
    return date(d.year, d.month, 1)

def month_end(d: date) -> date:
    last_day = calendar.monthrange(d.year, d.month)[1]
    return date(d.year, d.month, last_day)

def iter_months(start: date, end: date):
    y, m = start.year, start.month
    while (y < end.year) or (y == end.year and m <= end.month):
        yield date(y, m, 1)
        m += 1
        if m == 13:
            m = 1
            y += 1

def load_single_col_ids(cur, table_candidates, id_col="id"):
    """
    Try a list of table names and return IDs from the first one that exists.
    e.g., table_candidates = ['"order"', 'orders']
    """
    for t in table_candidates:
        try:
            cur.execute(f'SELECT {id_col} FROM {t};')
            rows = [r[0] for r in cur.fetchall()]
            if rows:
                return rows, t
        except Exception:
            conn.rollback()  # reset failed statement
            # try next candidate
    return [], None

try:
    # --- fetch regions and their branches (assumes branch.region exists) ---
    cur.execute("""
        SELECT DISTINCT region
        FROM branch
        WHERE region IS NOT NULL
        ORDER BY region;
    """)
    regions = [r[0] for r in cur.fetchall()]
    if not regions:
        raise RuntimeError("No regions found in branch.region")

    cur.execute("""
        SELECT region, branch_id
        FROM branch
        WHERE region IS NOT NULL
    """)
    branches_by_region = {}
    for region, bid in cur.fetchall():
        branches_by_region.setdefault(region, []).append(bid)

    # --- drivers (users) ---
    user_id_pool = []
    try:
        # Adjust the WHERE clause to match your "active driver" condition
        cur.execute('SELECT id FROM "user" WHERE status = 0;')
        user_id_pool = [r[0] for r in cur.fetchall()]
    except Exception:
        conn.rollback()

    if not user_id_pool:
        raise RuntimeError('No users available for driver_schedule.user_id (check "user" table and WHERE clause).')

    # --- orders (support both "order" and orders) ---
    order_ids, orders_table = load_single_col_ids(cur, ['"order"', 'orders'])
    if not order_ids:
        raise RuntimeError('Could not load order IDs (tried tables "order" and orders).')

    # --- trips ---
    trip_ids, trip_table = load_single_col_ids(cur, ['trip', 'trips'])
    if not trip_ids:
        raise RuntimeError('Could not load trip IDs (tried tables trip and trips).')

    status_choices = ["SCHEDULED", "DONE", "CANCELLED", "MISSED"]
    time_slots     = ["08:00", "10:00", "14:00", "18:00"]

    total_rows = 0

    for month_anchor in iter_months(START_DATE, END_DATE):
        m_start = max(month_start(month_anchor), START_DATE)
        m_end   = min(month_end(month_anchor), END_DATE)

        # skip if outside range (partial first/last months handled by bounds)
        if m_start > m_end:
            continue

        for region in regions:
            region_branches = branches_by_region.get(region, [])
            if not region_branches:
                # no branches for this region; skip
                continue

            n_rows = random.randint(60, 80)
            day_span = (m_end - m_start).days

            sch_rows = []
            for _ in range(n_rows):
                # pick a day within the month bounds
                d = m_start + timedelta(days=random.randint(0, day_span))

                # pick a timeslot; build t1/t2 around it for created/updated
                slot = random.choice(time_slots)
                hour, minute = map(int, slot.split(":"))
                start_dt = datetime(d.year, d.month, d.day, hour, minute)
                t1 = start_dt - timedelta(hours=random.randint(0, 12))  # createdAt around the slot
                t2 = start_dt + timedelta(hours=random.randint(1, 48))  # updatedAt after

                expected_l  = random.randint(50, 400)
                # optional: bias collected by status to feel realistic
                status = random.choice(status_choices)
                if status == "DONE":
                    collected_l = random.randint(max(10, expected_l - 50), expected_l + 30)
                elif status in ("CANCELLED", "MISSED"):
                    collected_l = random.randint(0, min(80, expected_l // 2))
                else:
                    collected_l = random.randint(10, 400)

                sch_rows.append((
                    random.choice([True, False]),            # to_be_tested
                    f"{expected_l} Litres",                  # expected_volume (TEXT)
                    f"{collected_l} Litres",                 # oil_collected  (TEXT)
                    fake.bothify(text="SIG########")[:255],  # signature
                    status[:255],                            # status
                    t1,                                      # "createdAt" (TIMESTAMP)
                    t2,                                      # "updatedAt" (TIMESTAMP)
                    pick(user_id_pool),                      # user_id (driver)
                    pick(order_ids),                         # order_id
                    d,                                       # date: Python date -> works for DATE or VARCHAR
                    slot,                                    # "time"
                    fake.name()[:255],                       # manager_name
                    pick(region_branches),                   # branch_id
                    pick(trip_ids),                          # trip_id
                    random.choice([True, False]),            # collected_oil_sample
                    random.randint(0, 1)                     # is_urgent
                ))

            # insert batch for this region+month
            insert_values_returning_ids(
                cur,
                '''
                INSERT INTO public.driver_schedule
                    (to_be_tested, expected_volume, oil_collected, signature, status,
                     "createdAt", "updatedAt", user_id, order_id, date, "time",
                     manager_name, branch_id, trip_id, collected_oil_sample, is_urgent)
                VALUES %s
                RETURNING id;
                ''',
                sch_rows
            )

            total_rows += len(sch_rows)

    conn.commit()
    print(f"Inserted {total_rows} driver_schedule rows between {START_DATE} and {END_DATE}.")
    print(f"Pools used — users: {len(user_id_pool)}, orders: {len(order_ids)} (from {orders_table}), trips: {len(trip_ids)} (from {trip_table})")

except Exception as e:
    conn.rollback()
    raise
finally:
    try:
        cur.close()
        conn.close()
    except Exception:
        pass
