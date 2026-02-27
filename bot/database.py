"""
Database Setup Module
SQLite database with all required tables
"""
import sqlite3
from datetime import datetime
from typing import Optional, List, Tuple, Any
from contextlib import contextmanager

DATABASE_NAME = "bot.db"

def init_db() -> None:
    """Initialize database with all required tables"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER UNIQUE NOT NULL,
                first_name TEXT NOT NULL,
                last_name TEXT,
                username TEXT,
                phone TEXT,
                target_score REAL,
                current_score REAL,
                premium_status INTEGER DEFAULT 0,
                premium_expiry TEXT,
                created_at TEXT NOT NULL
            )
        ''')
        
        # MockTests table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS mock_tests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                file_id TEXT,
                is_free INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            )
        ''')
        
        # Results table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                mock_id INTEGER NOT NULL,
                total_score REAL NOT NULL,
                reading_score REAL,
                listening_score REAL,
                grammar_score REAL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (telegram_id),
                FOREIGN KEY (mock_id) REFERENCES mock_tests (id)
            )
        ''')
        
        # PremiumRequests table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS premium_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                selected_plan TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (telegram_id)
            )
        ''')
        
        # Vocabulary table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS vocabulary (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                word TEXT NOT NULL,
                meaning TEXT NOT NULL,
                known_status INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (telegram_id)
            )
        ''')
        
        # VocabularyStats table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS vocabulary_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER UNIQUE NOT NULL,
                total_words INTEGER DEFAULT 0,
                known_words INTEGER DEFAULT 0,
                unknown_words INTEGER DEFAULT 0,
                progress_percent REAL DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users (telegram_id)
            )
        ''')
        
        conn.commit()

@contextmanager
def get_db_connection():
    """Context manager for database connections"""
    conn = sqlite3.connect(DATABASE_NAME)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

# ============= User Operations =============

def add_user(telegram_id: int, first_name: str, last_name: str = None, 
             username: str = None, phone: str = None, target_score: float = None,
             current_score: float = None) -> bool:
    """Add a new user to database"""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO users (telegram_id, first_name, last_name, username, 
                                 phone, target_score, current_score, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (telegram_id, first_name, last_name, username, phone, 
                  target_score, current_score, datetime.now().isoformat()))
            conn.commit()
            return True
    except sqlite3.IntegrityError:
        return False

def get_user(telegram_id: int) -> Optional[Tuple]:
    """Get user by telegram ID"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE telegram_id = ?', (telegram_id,))
        return cursor.fetchone()

def update_user_phone(telegram_id: int, phone: str) -> bool:
    """Update user's phone number"""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('UPDATE users SET phone = ? WHERE telegram_id = ?', 
                          (phone, telegram_id))
            conn.commit()
            return cursor.rowcount > 0
    except Exception:
        return False

def update_user_scores(telegram_id: int, target_score: float, current_score: float) -> bool:
    """Update user's target and current scores"""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE users SET target_score = ?, current_score = ? 
                WHERE telegram_id = ?
            ''', (target_score, current_score, telegram_id))
            conn.commit()
            return cursor.rowcount > 0
    except Exception:
        return False

def get_all_users() -> List[Tuple]:
    """Get all users"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users ORDER BY created_at DESC')
        return cursor.fetchall()

def get_users_count() -> int:
    """Get total number of users"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM users')
        return cursor.fetchone()[0]

# ============= Premium Operations =============

def is_premium(telegram_id: int) -> bool:
    """Check if user is premium and if not expired"""
    user = get_user(telegram_id)
    if not user:
        return False
    
    if not user['premium_status']:
        return False
    
    if user['premium_expiry']:
        expiry_date = datetime.fromisoformat(user['premium_expiry'])
        if expiry_date < datetime.now():
            # Auto-expire premium
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE users SET premium_status = 0, premium_expiry = NULL 
                    WHERE telegram_id = ?
                ''', (telegram_id,))
                conn.commit()
            return False
    
    return True

def activate_premium(telegram_id: int, days: int) -> bool:
    """Activate premium for user for specified days"""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            expiry_date = datetime.now()
            
            # Get current expiry if premium is already active
            user = get_user(telegram_id)
            if user and user['premium_expiry']:
                existing_expiry = datetime.fromisoformat(user['premium_expiry'])
                if existing_expiry > datetime.now():
                    expiry_date = existing_expiry
            
            # Add days to expiry
            from datetime import timedelta
            new_expiry = expiry_date + timedelta(days=days)
            
            cursor.execute('''
                UPDATE users SET premium_status = 1, premium_expiry = ?
                WHERE telegram_id = ?
            ''', (new_expiry.isoformat(), telegram_id))
            conn.commit()
            return cursor.rowcount > 0
    except Exception:
        return False

def add_premium_request(telegram_id: int, plan: str) -> int:
    """Add premium request"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO premium_requests (user_id, selected_plan, status, created_at)
            VALUES (?, ?, 'pending', ?)
        ''', (telegram_id, plan, datetime.now().isoformat()))
        conn.commit()
        return cursor.lastrowid

def get_pending_premium_requests() -> List[Tuple]:
    """Get all pending premium requests"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT pr.*, u.first_name, u.last_name, u.username, u.phone
            FROM premium_requests pr
            JOIN users u ON pr.user_id = u.telegram_id
            WHERE pr.status = 'pending'
            ORDER BY pr.created_at DESC
        ''')
        return cursor.fetchall()

def approve_premium_request(request_id: int) -> bool:
    """Approve premium request"""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Get request details
            cursor.execute('SELECT * FROM premium_requests WHERE id = ?', (request_id,))
            request = cursor.fetchone()
            
            if not request:
                return False
            
            # Parse plan to get days
            plan = request['selected_plan']
            days = 30
            if '3 oy' in plan:
                days = 90
            elif '1 yil' in plan:
                days = 365
            
            # Activate premium
            activate_premium(request['user_id'], days)
            
            # Update request status
            cursor.execute('''
                UPDATE premium_requests SET status = 'approved' WHERE id = ?
            ''', (request_id,))
            conn.commit()
            return True
    except Exception:
        return False

# ============= Mock Test Operations =============

def get_all_mock_tests() -> List[Tuple]:
    """Get all mock tests"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM mock_tests ORDER BY id')
        return cursor.fetchall()

def get_mock_test(mock_id: int) -> Optional[Tuple]:
    """Get mock test by ID"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM mock_tests WHERE id = ?', (mock_id,))
        return cursor.fetchone()

def add_mock_test(title: str, file_id: str = None, is_free: bool = False) -> int:
    """Add new mock test"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO mock_tests (title, file_id, is_free, created_at)
            VALUES (?, ?, ?, ?)
        ''', (title, file_id, 1 if is_free else 0, datetime.now().isoformat()))
        conn.commit()
        return cursor.lastrowid

def update_mock_test(mock_id: int, title: str = None, file_id: str = None, 
                     is_free: bool = None) -> bool:
    """Update mock test"""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            updates = []
            params = []
            
            if title:
                updates.append('title = ?')
                params.append(title)
            if file_id:
                updates.append('file_id = ?')
                params.append(file_id)
            if is_free is not None:
                updates.append('is_free = ?')
                params.append(1 if is_free else 0)
            
            if not updates:
                return False
            
            params.append(mock_id)
            cursor.execute(f'''
                UPDATE mock_tests SET {", ".join(updates)} WHERE id = ?
            ''', params)
            conn.commit()
            return cursor.rowcount > 0
    except Exception:
        return False

def delete_mock_test(mock_id: int) -> bool:
    """Delete mock test"""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM results WHERE mock_id = ?', (mock_id,))
            cursor.execute('DELETE FROM mock_tests WHERE id = ?', (mock_id,))
            conn.commit()
            return True
    except Exception:
        return False

# ============= Results Operations =============

def add_result(user_id: int, mock_id: int, total_score: float,
               reading_score: float = None, listening_score: float = None,
               grammar_score: float = None) -> int:
    """Add test result"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO results (user_id, mock_id, total_score, reading_score,
                               listening_score, grammar_score, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (user_id, mock_id, total_score, reading_score, listening_score,
              grammar_score, datetime.now().isoformat()))
        conn.commit()
        return cursor.lastrowid

def get_user_results(telegram_id: int, limit: int = None) -> List[Tuple]:
    """Get user's test results"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        if limit:
            cursor.execute('''
                SELECT r.*, m.title as mock_title
                FROM results r
                JOIN mock_tests m ON r.mock_id = m.id
                WHERE r.user_id = ?
                ORDER BY r.created_at DESC
                LIMIT ?
            ''', (telegram_id, limit))
        else:
            cursor.execute('''
                SELECT r.*, m.title as mock_title
                FROM results r
                JOIN mock_tests m ON r.mock_id = m.id
                WHERE r.user_id = ?
                ORDER BY r.created_at DESC
            ''', (telegram_id,))
        return cursor.fetchall()

def get_user_stats(telegram_id: int) -> dict:
    """Get user's test statistics"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # Total tests
        cursor.execute('''
            SELECT COUNT(*) FROM results WHERE user_id = ?
        ''', (telegram_id,))
        total_tests = cursor.fetchone()[0]
        
        if total_tests == 0:
            return {
                'total_tests': 0,
                'highest_score': 0,
                'average_score': 0,
                'last_5_results': []
            }
        
        # Highest score
        cursor.execute('''
            SELECT MAX(total_score) FROM results WHERE user_id = ?
        ''', (telegram_id,))
        highest_score = cursor.fetchone()[0] or 0
        
        # Average score
        cursor.execute('''
            SELECT AVG(total_score) FROM results WHERE user_id = ?
        ''', (telegram_id,))
        average_score = cursor.fetchone()[0] or 0
        
        # Last 5 results
        cursor.execute('''
            SELECT r.*, m.title as mock_title
            FROM results r
            JOIN mock_tests m ON r.mock_id = m.id
            WHERE r.user_id = ?
            ORDER BY r.created_at DESC
            LIMIT 5
        ''', (telegram_id,))
        last_5_results = cursor.fetchall()
        
        return {
            'total_tests': total_tests,
            'highest_score': highest_score,
            'average_score': round(average_score, 1),
            'last_5_results': last_5_results
        }

def get_mock_test_result(telegram_id: int, mock_id: int) -> Optional[Tuple]:
    """Get specific test result"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT r.*, m.title as mock_title
            FROM results r
            JOIN mock_tests m ON r.mock_id = m.id
            WHERE r.user_id = ? AND r.mock_id = ?
            ORDER BY r.created_at DESC
            LIMIT 1
        ''', (telegram_id, mock_id))
        return cursor.fetchone()

# ============= Vocabulary Operations =============

def add_vocabulary(telegram_id: int, word: str, meaning: str) -> int:
    """Add vocabulary word"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO vocabulary (user_id, word, meaning, created_at)
            VALUES (?, ?, ?, ?)
        ''', (telegram_id, word, meaning, datetime.now().isoformat()))
        conn.commit()
        
        # Update stats
        update_vocabulary_stats(telegram_id)
        
        return cursor.lastrowid

def get_user_vocabulary(telegram_id: int) -> List[Tuple]:
    """Get user's vocabulary"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM vocabulary WHERE user_id = ? ORDER BY id
        ''', (telegram_id,))
        return cursor.fetchall()

def update_vocabulary_status(telegram_id: int, word_id: int, known: bool) -> bool:
    """Update word known status"""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE vocabulary SET known_status = ? WHERE id = ? AND user_id = ?
            ''', (1 if known else 0, word_id, telegram_id))
            conn.commit()
            
            # Update stats
            update_vocabulary_stats(telegram_id)
            
            return cursor.rowcount > 0
    except Exception:
        return False

def get_vocabulary_by_id(word_id: int) -> Optional[Tuple]:
    """Get vocabulary word by ID"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM vocabulary WHERE id = ?', (word_id,))
        return cursor.fetchone()

def delete_vocabulary(word_id: int, telegram_id: int) -> bool:
    """Delete vocabulary word"""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                DELETE FROM vocabulary WHERE id = ? AND user_id = ?
            ''', (word_id, telegram_id))
            conn.commit()
            
            # Update stats
            update_vocabulary_stats(telegram_id)
            
            return cursor.rowcount > 0
    except Exception:
        return False

def update_vocabulary_stats(telegram_id: int) -> bool:
    """Update vocabulary statistics"""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Get counts
            cursor.execute('''
                SELECT COUNT(*) FROM vocabulary WHERE user_id = ?
            ''', (telegram_id,))
            total = cursor.fetchone()[0]
            
            cursor.execute('''
                SELECT COUNT(*) FROM vocabulary WHERE user_id = ? AND known_status = 1
            ''', (telegram_id,))
            known = cursor.fetchone()[0]
            
            unknown = total - known
            progress = (known / total * 100) if total > 0 else 0
            
            # Upsert stats
            cursor.execute('''
                INSERT INTO vocabulary_stats (user_id, total_words, known_words, 
                                             unknown_words, progress_percent)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    total_words = excluded.total_words,
                    known_words = excluded.known_words,
                    unknown_words = excluded.unknown_words,
                    progress_percent = excluded.progress_percent
            ''', (telegram_id, total, known, unknown, progress))
            conn.commit()
            
            return True
    except Exception:
        return False

def get_vocabulary_stats(telegram_id: int) -> Optional[Tuple]:
    """Get vocabulary statistics"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM vocabulary_stats WHERE user_id = ?
        ''', (telegram_id,))
        return cursor.fetchone()

def clear_user_vocabulary(telegram_id: int) -> bool:
    """Clear all user's vocabulary"""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM vocabulary WHERE user_id = ?', (telegram_id,))
            cursor.execute('DELETE FROM vocabulary_stats WHERE user_id = ?', (telegram_id,))
            conn.commit()
            return True
    except Exception:
        return False
