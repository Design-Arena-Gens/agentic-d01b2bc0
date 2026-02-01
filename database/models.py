"""Database models and functions for Helvetia Meta."""
import aiosqlite
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import config


async def init_db():
    """Initialize database with required tables."""
    async with aiosqlite.connect(config.DATABASE_PATH) as db:
        # Users table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                trial_used INTEGER DEFAULT 0,
                subscription_type TEXT DEFAULT 'trial',
                subscription_expires TIMESTAMP,
                processes_count INTEGER DEFAULT 0
            )
        """)

        # Payments table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                invoice_id TEXT UNIQUE,
                amount REAL,
                currency TEXT,
                status TEXT DEFAULT 'pending',
                subscription_type TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                paid_at TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        """)

        # Processing history
        await db.execute("""
            CREATE TABLE IF NOT EXISTS processing_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                file_type TEXT,
                file_size INTEGER,
                processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        """)

        await db.commit()


async def add_user(user_id: int, username: str = None, first_name: str = None) -> bool:
    """Add new user or update existing."""
    async with aiosqlite.connect(config.DATABASE_PATH) as db:
        await db.execute("""
            INSERT INTO users (user_id, username, first_name)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                username = excluded.username,
                first_name = excluded.first_name
        """, (user_id, username, first_name))
        await db.commit()
        return True


async def get_user(user_id: int) -> Optional[Dict[str, Any]]:
    """Get user information."""
    async with aiosqlite.connect(config.DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM users WHERE user_id = ?", (user_id,)
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                return dict(row)
            return None


async def check_subscription(user_id: int) -> Dict[str, Any]:
    """
    Check user subscription status.
    Returns: {
        'active': bool,
        'type': str (trial/month/lifetime),
        'remaining': int (for trial),
        'expires': datetime or None
    }
    """
    user = await get_user(user_id)
    if not user:
        return {'active': False, 'type': 'none', 'remaining': 0, 'expires': None}

    sub_type = user['subscription_type']
    expires = user['subscription_expires']
    processes = user['processes_count']
    trial_used = user['trial_used']

    # Lifetime subscription
    if sub_type == 'lifetime':
        return {'active': True, 'type': 'lifetime', 'remaining': -1, 'expires': None}

    # Monthly subscription
    if sub_type == 'month' and expires:
        expires_dt = datetime.fromisoformat(expires)
        if expires_dt > datetime.now():
            return {
                'active': True,
                'type': 'month',
                'remaining': -1,
                'expires': expires_dt
            }

    # Trial
    if not trial_used:
        remaining = config.TRIAL_PROCESSES - processes
        if remaining > 0:
            return {
                'active': True,
                'type': 'trial',
                'remaining': remaining,
                'expires': None
            }

    return {'active': False, 'type': 'expired', 'remaining': 0, 'expires': None}


async def use_process(user_id: int) -> bool:
    """Increment user's process count. Returns True if allowed."""
    sub_status = await check_subscription(user_id)
    if not sub_status['active']:
        return False

    async with aiosqlite.connect(config.DATABASE_PATH) as db:
        await db.execute("""
            UPDATE users
            SET processes_count = processes_count + 1
            WHERE user_id = ?
        """, (user_id,))

        # Mark trial as used after first process
        if sub_status['type'] == 'trial':
            await db.execute("""
                UPDATE users
                SET trial_used = 1
                WHERE user_id = ? AND trial_used = 0
            """, (user_id,))

        await db.commit()
        return True


async def activate_subscription(user_id: int, sub_type: str) -> bool:
    """Activate paid subscription (month or lifetime)."""
    async with aiosqlite.connect(config.DATABASE_PATH) as db:
        if sub_type == 'month':
            expires = datetime.now() + timedelta(days=30)
            await db.execute("""
                UPDATE users
                SET subscription_type = ?,
                    subscription_expires = ?
                WHERE user_id = ?
            """, (sub_type, expires.isoformat(), user_id))
        elif sub_type == 'lifetime':
            await db.execute("""
                UPDATE users
                SET subscription_type = ?,
                    subscription_expires = NULL
                WHERE user_id = ?
            """, (sub_type, user_id))
        else:
            return False

        await db.commit()
        return True


async def add_payment(
    user_id: int,
    invoice_id: str,
    amount: float,
    currency: str,
    subscription_type: str
) -> int:
    """Create payment record."""
    async with aiosqlite.connect(config.DATABASE_PATH) as db:
        cursor = await db.execute("""
            INSERT INTO payments (user_id, invoice_id, amount, currency, subscription_type)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, invoice_id, amount, currency, subscription_type))
        await db.commit()
        return cursor.lastrowid


async def update_payment_status(invoice_id: str, status: str) -> Optional[int]:
    """
    Update payment status and return user_id if payment is successful.
    """
    async with aiosqlite.connect(config.DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row

        # Get payment info
        async with db.execute(
            "SELECT * FROM payments WHERE invoice_id = ?", (invoice_id,)
        ) as cursor:
            payment = await cursor.fetchone()
            if not payment:
                return None

        # Update status
        await db.execute("""
            UPDATE payments
            SET status = ?,
                paid_at = CASE WHEN ? = 'paid' THEN CURRENT_TIMESTAMP ELSE paid_at END
            WHERE invoice_id = ?
        """, (status, status, invoice_id))
        await db.commit()

        # If paid, activate subscription
        if status == 'paid':
            user_id = payment['user_id']
            sub_type = payment['subscription_type']
            await activate_subscription(user_id, sub_type)
            return user_id

        return None


async def add_processing_record(user_id: int, file_type: str, file_size: int):
    """Add processing history record."""
    async with aiosqlite.connect(config.DATABASE_PATH) as db:
        await db.execute("""
            INSERT INTO processing_history (user_id, file_type, file_size)
            VALUES (?, ?, ?)
        """, (user_id, file_type, file_size))
        await db.commit()


async def get_user_stats(user_id: int) -> Dict[str, Any]:
    """Get user statistics."""
    async with aiosqlite.connect(config.DATABASE_PATH) as db:
        async with db.execute("""
            SELECT COUNT(*) as total_processed,
                   SUM(CASE WHEN file_type = 'photo' THEN 1 ELSE 0 END) as photos,
                   SUM(CASE WHEN file_type = 'video' THEN 1 ELSE 0 END) as videos
            FROM processing_history
            WHERE user_id = ?
        """, (user_id,)) as cursor:
            row = await cursor.fetchone()
            return {
                'total_processed': row[0] or 0,
                'photos': row[1] or 0,
                'videos': row[2] or 0
            }
