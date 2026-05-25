CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    name TEXT DEFAULT 'User',
    username TEXT UNIQUE,
    email TEXT UNIQUE,
    contact TEXT,
    password_hash TEXT,
    role TEXT DEFAULT 'user', -- 'user', 'admin', 'pro'
    createdAt DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    content TEXT,
    sender TEXT,
    sentimentScore REAL,
    sentimentLabel TEXT,
    emotion TEXT,
    createdAt DATETIME DEFAULT CURRENT_TIMESTAMP,
    userId TEXT,
    isCrisis INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS mood_logs (
    id TEXT PRIMARY KEY,
    moodLevel INTEGER,
    note TEXT,
    createdAt DATETIME DEFAULT CURRENT_TIMESTAMP,
    userId TEXT
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id TEXT PRIMARY KEY,
    action TEXT,
    userId TEXT,
    targetUserId TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);
