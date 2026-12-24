"""align models with MVP requirements

Revision ID: 0fc1b3c2a5d4
Revises: 00381ebe17a6
Create Date: 2026-12-22

"""

import sqlalchemy as sa
from alembic import op

revision = "0fc1b3c2a5d4"
down_revision = "00381ebe17a6"
branch_labels = None
depends_on = None


SIGNAL_TYPES = ("TEMPERATURE", "VOLTAGE", "CURRENT", "POWER", "FREQUENCY", "PRESSURE")


def upgrade() -> None:
    # op.add_column не создаёт enum-тип автоматически — создаём его явно  # noqa: RUF003
    sa.Enum(*SIGNAL_TYPES, name="signaltype").create(op.get_bind(), checkfirst=True)
    op.add_column(
        "sensors",
        sa.Column(
            "signal_type",
            sa.Enum(
                *SIGNAL_TYPES,
                name="signaltype",
            ),
            nullable=True,
        ),
    )
    op.add_column(
        "sensors",
        sa.Column(
            "unit",
            sa.Enum(
                "CELSIUS",
                "VOLT",
                "AMPERE",
                "WATT",
                "HERTZ",
                "PASCAL",
                name="signalunit",
            ),
            nullable=True,
        ),
    )
    op.execute("ALTER TABLE emulation_sessions ADD COLUMN IF NOT EXISTS sensor_id INTEGER")
    op.create_foreign_key(
        "fk_emulation_sessions_sensor_id",
        "emulation_sessions",
        "sensors",
        ["sensor_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index(
        "ix_emulation_sessions_sensor_id",
        "emulation_sessions",
        ["sensor_id"],
        unique=False,
    )
    op.execute("DELETE FROM emulation_sessions WHERE sensor_id IS NULL")
    op.alter_column("emulation_sessions", "sensor_id", existing_type=sa.Integer(), nullable=False)
    op.execute("""
        UPDATE sensors
        SET signal_type = CASE signal_type_unit::text
            WHEN 'CELSIUS' THEN 'TEMPERATURE'
            WHEN 'VOLT' THEN 'VOLTAGE'
            WHEN 'AMPERE' THEN 'CURRENT'
            WHEN 'WATT' THEN 'POWER'
            WHEN 'HERTZ' THEN 'FREQUENCY'
            WHEN 'PASCAL' THEN 'PRESSURE'
        END::signaltype,
        unit = signal_type_unit::text::signalunit
        WHERE signal_type_unit IS NOT NULL
    """)
    op.execute("""
        UPDATE sensors
        SET signal_type = 'TEMPERATURE',
            unit = 'CELSIUS'
        WHERE signal_type IS NULL OR unit IS NULL
    """)
    op.alter_column(
        "sensors", "signal_type", existing_type=sa.Enum(name="signaltype"), nullable=False
    )
    op.alter_column("sensors", "unit", existing_type=sa.Enum(name="signalunit"), nullable=False)
    op.drop_column("sensors", "signal_type_unit")
    op.alter_column(
        "emulation_sessions", "stopped_at", existing_type=sa.DateTime(timezone=True), nullable=True
    )
    op.alter_column(
        "alerts", "acknowledged_at", existing_type=sa.DateTime(timezone=True), nullable=True
    )
    op.alter_column(
        "alerts", "resolved_at", existing_type=sa.DateTime(timezone=True), nullable=True
    )
    op.alter_column("alerts", "acknowledged_by_id", existing_type=sa.Integer(), nullable=True)
    op.alter_column(
        "users",
        "password_hash",
        type_=sa.String(length=255),
        existing_type=sa.String(length=60),
        nullable=False,
    )
    op.execute("ALTER TYPE alertseverity ADD VALUE IF NOT EXISTS 'WARNING'")
    op.execute("ALTER TYPE alertstatus ADD VALUE IF NOT EXISTS 'FIRING'")
    for event_type in (
        "USER_CREATED",
        "USER_UPDATED",
        "EQUIPMENT_CREATED",
        "EQUIPMENT_UPDATED",
        "EQUIPMENT_DELETED",
        "SENSOR_CREATED",
        "SENSOR_UPDATED",
        "SENSOR_ENABLED",
        "SENSOR_DISABLED",
        "EMULATION_STARTED",
        "EMULATION_STOPPED",
        "EMULATION_FAILED",
        "TELEMETRY_RECEIVED",
    ):
        op.execute(f"ALTER TYPE eventtype ADD VALUE IF NOT EXISTS '{event_type}'")


def downgrade() -> None:
    op.drop_index("ix_emulation_sessions_sensor_id", table_name="emulation_sessions")
    op.drop_constraint("fk_emulation_sessions_sensor_id", "emulation_sessions", type_="foreignkey")
    op.drop_column("emulation_sessions", "sensor_id")
    op.drop_column("sensors", "unit")
    op.drop_column("sensors", "signal_type")
    op.alter_column(
        "users",
        "password_hash",
        type_=sa.String(length=60),
        existing_type=sa.String(length=255),
        nullable=False,
    )
    sa.Enum(*SIGNAL_TYPES, name="signaltype").drop(op.get_bind(), checkfirst=True)
