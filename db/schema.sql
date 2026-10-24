DROP TABLE IF EXISTS interactions;
DROP TABLE IF EXISTS items;
DROP TABLE IF EXISTS users;

CREATE TABLE items (
    item_idx INT PRIMARY KEY, parent_asin TEXT, title TEXT, image_url TEXT,
    category_l2 TEXT, store TEXT, price DOUBLE PRECISION
);
CREATE TABLE users (user_idx INT PRIMARY KEY, user_id TEXT);
CREATE TABLE interactions (user_idx INT, item_idx INT, rating REAL, ts TIMESTAMP);
