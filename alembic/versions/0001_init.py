from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0001_init'
down_revision = None
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('email', sa.String(length=255), nullable=False, unique=True, index=True),
        sa.Column('full_name', sa.String(length=255), nullable=True),
        sa.Column('hashed_password', sa.String(length=255), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.sql.expression.true()),
        sa.Column('is_superuser', sa.Boolean(), nullable=False, server_default=sa.sql.expression.false()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
    )

    op.create_table(
        'refresh_tokens',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete="CASCADE"), nullable=False, index=True),
        sa.Column('jti', sa.String(length=64), nullable=False, index=True),
        sa.Column('token_hash', sa.String(length=64), nullable=False, unique=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('revoked', sa.Boolean(), nullable=False, server_default=sa.sql.expression.false()),
    )
    op.create_index('ix_refresh_tokens_user_jti', 'refresh_tokens', ['user_id', 'jti'], unique=True)

    # Example MV (commented): uncomment and adjust to your schema.
    # op.execute("""
    #   CREATE MATERIALIZED VIEW volumes_by_region_mv AS
    #   SELECT region, DATE_TRUNC('month', collected_at) AS month, SUM(liters) AS total_liters
    #   FROM oil_collections
    #   GROUP BY region, DATE_TRUNC('month', collected_at);
    # """)
    #
    # For CONCURRENT REFRESH, add a unique index:
    # op.execute("""
    #   CREATE UNIQUE INDEX ON volumes_by_region_mv (region, month);
    # """)

def downgrade() -> None:
    # op.execute("DROP MATERIALIZED VIEW IF EXISTS volumes_by_region_mv")
    op.drop_index('ix_refresh_tokens_user_jti', table_name='refresh_tokens')
    op.drop_table('refresh_tokens')
    op.drop_table('users')
