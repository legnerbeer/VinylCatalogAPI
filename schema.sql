-- ============================================================
--  Vinyl Catalog — MariaDB Schema
-- ============================================================

-- MariaDB uses different settings for foreign keys, usually on by default
SET FOREIGN_KEY_CHECKS = 1;

-- ------------------------------------------------------------
--  Users
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    -- Using UUID for ID, generated automatically on insert
    id                    CHAR(36) PRIMARY KEY DEFAULT (UUID()),
    username              VARCHAR(191) NOT NULL UNIQUE,
    email                 VARCHAR(191) NOT NULL UNIQUE,
    password_hash         VARCHAR(255) NOT NULL,
    full_name             VARCHAR(255),
    is_verified           TINYINT(1) NOT NULL DEFAULT 0 CHECK(is_verified IN (0, 1)),
    verify_code           VARCHAR(100),
    verify_code_expires   DATETIME,
    created_at            TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    -- MariaDB handles auto-update timestamps natively
    updated_at            TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- ------------------------------------------------------------
--  Artists
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS artists (
    id          CHAR(36) PRIMARY KEY DEFAULT (UUID()),
    name        VARCHAR(255) NOT NULL,
    country     VARCHAR(100),
    bio         TEXT,
    formed_year INT
);

-- ------------------------------------------------------------
--  Genres
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS genres (
    id          CHAR(36) PRIMARY KEY DEFAULT (UUID()),
    name        VARCHAR(100) NOT NULL UNIQUE,
    description TEXT
);

-- ------------------------------------------------------------
--  Labels
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS labels (
    id           CHAR(36) PRIMARY KEY DEFAULT (UUID()),
    name         VARCHAR(255) NOT NULL,
    country      VARCHAR(100),
    founded_year INT
);

-- ------------------------------------------------------------
--  Albums
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS albums (
    id              CHAR(36) PRIMARY KEY DEFAULT (UUID()),
    artist_id       CHAR(36) NOT NULL,
    label_id        CHAR(36),
    title           VARCHAR(255) NOT NULL,
    release_year    INT,
    cover_image_url VARCHAR(512),
    CONSTRAINT fk_albums_artist FOREIGN KEY (artist_id) REFERENCES artists(id) ON DELETE CASCADE,
    CONSTRAINT fk_albums_label FOREIGN KEY (label_id) REFERENCES labels(id) ON DELETE SET NULL
);

-- ------------------------------------------------------------
--  Album ↔ Genre (many-to-many)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS album_genres (
    album_id  CHAR(36) NOT NULL,
    genre_id  CHAR(36) NOT NULL,
    PRIMARY KEY (album_id, genre_id),
    CONSTRAINT fk_ag_album FOREIGN KEY (album_id) REFERENCES albums(id) ON DELETE CASCADE,
    CONSTRAINT fk_ag_genre FOREIGN KEY (genre_id) REFERENCES genres(id) ON DELETE CASCADE
);

-- ------------------------------------------------------------
--  Tracks
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tracks (
    id               CHAR(36) PRIMARY KEY DEFAULT (UUID()),
    album_id         CHAR(36) NOT NULL,
    track_number     INT NOT NULL,
    title            VARCHAR(255) NOT NULL,
    duration_seconds INT,
    UNIQUE (album_id, track_number),
    CONSTRAINT fk_tracks_album FOREIGN KEY (album_id) REFERENCES albums(id) ON DELETE CASCADE
);

-- ------------------------------------------------------------
--  Vinyl Records (pressings)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS vinyl_records (
    id            CHAR(36) PRIMARY KEY DEFAULT (UUID()),
    album_id      CHAR(36) NOT NULL,
    format        ENUM('LP', 'EP', 'Single', '10"', '7"') DEFAULT 'LP',
    color         VARCHAR(50) DEFAULT 'Black',
    vinyl_condition ENUM('M', 'NM', 'VG+', 'VG', 'G+', 'G', 'F', 'P') DEFAULT 'NM',
    pressing_year INT,
    rpm           ENUM('33', '45', '78') DEFAULT '33',
    CONSTRAINT fk_vinyl_album FOREIGN KEY (album_id) REFERENCES albums(id) ON DELETE CASCADE
);

-- ------------------------------------------------------------
--  User Collections
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS user_collections (
    id          CHAR(36) PRIMARY KEY DEFAULT (UUID()),
    user_id     CHAR(36) NOT NULL,
    name        VARCHAR(255) NOT NULL,
    description TEXT,
    is_public   TINYINT(1) NOT NULL DEFAULT 0 CHECK(is_public IN (0, 1)),
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_collections_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ------------------------------------------------------------
--  Collection Items
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS collection_items (
    id            CHAR(36) PRIMARY KEY DEFAULT (UUID()),
    collection_id CHAR(36) NOT NULL,
    vinyl_id      CHAR(36) NOT NULL,
    personal_note TEXT,
    added_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (collection_id, vinyl_id),
    CONSTRAINT fk_items_collection FOREIGN KEY (collection_id) REFERENCES user_collections(id) ON DELETE CASCADE,
    CONSTRAINT fk_items_vinyl FOREIGN KEY (vinyl_id) REFERENCES vinyl_records(id) ON DELETE CASCADE
);

-- ------------------------------------------------------------
--  Shared Collections
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS shared_collections (
    id                   CHAR(36) PRIMARY KEY DEFAULT (UUID()),
    collection_id        CHAR(36) NOT NULL,
    shared_by_user_id    CHAR(36) NOT NULL,
    shared_with_user_id  CHAR(36) NOT NULL,
    shared_at            TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (collection_id, shared_with_user_id),
    CONSTRAINT fk_shared_coll FOREIGN KEY (collection_id) REFERENCES user_collections(id) ON DELETE CASCADE,
    CONSTRAINT fk_shared_by   FOREIGN KEY (shared_by_user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_shared_with FOREIGN KEY (shared_with_user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ------------------------------------------------------------
--  User Follows
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS user_follows (
    id           CHAR(36) PRIMARY KEY DEFAULT (UUID()),
    follower_id  CHAR(36) NOT NULL,
    following_id CHAR(36) NOT NULL,
    followed_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (follower_id, following_id),
    CHECK (follower_id != following_id),
    CONSTRAINT fk_follows_follower  FOREIGN KEY (follower_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_follows_following FOREIGN KEY (following_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ------------------------------------------------------------
--  Token Blocklist
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS token_blocklist (
    id         CHAR(36) PRIMARY KEY DEFAULT (UUID()),
    token      TEXT NOT NULL, -- Tokens can be long, but keep in mind TEXT cannot be UNIQUE without a prefix length in MariaDB.
    blocked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);