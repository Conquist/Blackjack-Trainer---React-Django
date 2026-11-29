-- Esquema SQL de Blackjack Trainer (SQLite), generado con sqlmigrate.
-- No editar a mano: python manage.py export_schema

-- users.0001_initial
BEGIN;
--
-- Create model User
--
CREATE TABLE "users_user" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "password" varchar(128) NOT NULL, "last_login" datetime NULL, "is_superuser" bool NOT NULL, "username" varchar(150) NOT NULL UNIQUE, "first_name" varchar(150) NOT NULL, "last_name" varchar(150) NOT NULL, "email" varchar(254) NOT NULL, "is_staff" bool NOT NULL, "is_active" bool NOT NULL, "date_joined" datetime NOT NULL, "virtual_balance" decimal NOT NULL);
CREATE TABLE "users_user_groups" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "user_id" bigint NOT NULL REFERENCES "users_user" ("id") DEFERRABLE INITIALLY DEFERRED, "group_id" integer NOT NULL REFERENCES "auth_group" ("id") DEFERRABLE INITIALLY DEFERRED);
CREATE TABLE "users_user_user_permissions" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "user_id" bigint NOT NULL REFERENCES "users_user" ("id") DEFERRABLE INITIALLY DEFERRED, "permission_id" integer NOT NULL REFERENCES "auth_permission" ("id") DEFERRABLE INITIALLY DEFERRED);
CREATE UNIQUE INDEX "users_user_groups_user_id_group_id_b88eab82_uniq" ON "users_user_groups" ("user_id", "group_id");
CREATE INDEX "users_user_groups_user_id_5f6f5a90" ON "users_user_groups" ("user_id");
CREATE INDEX "users_user_groups_group_id_9afc8d0e" ON "users_user_groups" ("group_id");
CREATE UNIQUE INDEX "users_user_user_permissions_user_id_permission_id_43338c45_uniq" ON "users_user_user_permissions" ("user_id", "permission_id");
CREATE INDEX "users_user_user_permissions_user_id_20aca447" ON "users_user_user_permissions" ("user_id");
CREATE INDEX "users_user_user_permissions_permission_id_0b93982e" ON "users_user_user_permissions" ("permission_id");
COMMIT;

-- users.0002_experience_level_and_balance_transactions
BEGIN;
--
-- Create model BalanceTransaction
--
CREATE TABLE "users_balancetransaction" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "kind" varchar(10) NOT NULL, "amount" decimal NOT NULL, "balance_after" decimal NOT NULL, "created_at" datetime NOT NULL);
--
-- Add field experience_level to user
--
CREATE TABLE "new__users_user" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "password" varchar(128) NOT NULL, "last_login" datetime NULL, "is_superuser" bool NOT NULL, "username" varchar(150) NOT NULL UNIQUE, "first_name" varchar(150) NOT NULL, "last_name" varchar(150) NOT NULL, "email" varchar(254) NOT NULL, "is_staff" bool NOT NULL, "is_active" bool NOT NULL, "date_joined" datetime NOT NULL, "virtual_balance" decimal NOT NULL, "experience_level" varchar(10) NOT NULL);
INSERT INTO "new__users_user" ("id", "password", "last_login", "is_superuser", "username", "first_name", "last_name", "email", "is_staff", "is_active", "date_joined", "virtual_balance", "experience_level") SELECT "id", "password", "last_login", "is_superuser", "username", "first_name", "last_name", "email", "is_staff", "is_active", "date_joined", "virtual_balance", 'basic' FROM "users_user";
DROP TABLE "users_user";
ALTER TABLE "new__users_user" RENAME TO "users_user";
CREATE INDEX "users_balancetransaction_created_at_e6e42c0c" ON "users_balancetransaction" ("created_at");
--
-- Create constraint users_user_balance_non_negative on model user
--
CREATE TABLE "new__users_user" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "password" varchar(128) NOT NULL, "last_login" datetime NULL, "is_superuser" bool NOT NULL, "username" varchar(150) NOT NULL UNIQUE, "first_name" varchar(150) NOT NULL, "last_name" varchar(150) NOT NULL, "email" varchar(254) NOT NULL, "is_staff" bool NOT NULL, "is_active" bool NOT NULL, "date_joined" datetime NOT NULL, "virtual_balance" decimal NOT NULL, "experience_level" varchar(10) NOT NULL, CONSTRAINT "users_user_balance_non_negative" CHECK ("virtual_balance" >= '0'));
INSERT INTO "new__users_user" ("id", "password", "last_login", "is_superuser", "username", "first_name", "last_name", "email", "is_staff", "is_active", "date_joined", "virtual_balance", "experience_level") SELECT "id", "password", "last_login", "is_superuser", "username", "first_name", "last_name", "email", "is_staff", "is_active", "date_joined", "virtual_balance", "experience_level" FROM "users_user";
DROP TABLE "users_user";
ALTER TABLE "new__users_user" RENAME TO "users_user";
--
-- Create constraint users_user_experience_level_valid on model user
--
CREATE TABLE "new__users_user" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "password" varchar(128) NOT NULL, "last_login" datetime NULL, "is_superuser" bool NOT NULL, "username" varchar(150) NOT NULL UNIQUE, "first_name" varchar(150) NOT NULL, "last_name" varchar(150) NOT NULL, "email" varchar(254) NOT NULL, "is_staff" bool NOT NULL, "is_active" bool NOT NULL, "date_joined" datetime NOT NULL, "virtual_balance" decimal NOT NULL, "experience_level" varchar(10) NOT NULL, CONSTRAINT "users_user_balance_non_negative" CHECK ("virtual_balance" >= '0'), CONSTRAINT "users_user_experience_level_valid" CHECK ("experience_level" IN ('none', 'basic', 'counter')));
INSERT INTO "new__users_user" ("id", "password", "last_login", "is_superuser", "username", "first_name", "last_name", "email", "is_staff", "is_active", "date_joined", "virtual_balance", "experience_level") SELECT "id", "password", "last_login", "is_superuser", "username", "first_name", "last_name", "email", "is_staff", "is_active", "date_joined", "virtual_balance", "experience_level" FROM "users_user";
DROP TABLE "users_user";
ALTER TABLE "new__users_user" RENAME TO "users_user";
--
-- Create constraint users_user_email_ci_unique on model user
--
CREATE UNIQUE INDEX "users_user_email_ci_unique" ON "users_user" ((LOWER("email"))) WHERE NOT ("email" = '');
--
-- Add field round to balancetransaction
--
ALTER TABLE "users_balancetransaction" ADD COLUMN "round_id" bigint NULL REFERENCES "game_round" ("id") DEFERRABLE INITIALLY DEFERRED;
--
-- Add field user to balancetransaction
--
CREATE TABLE "new__users_balancetransaction" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "kind" varchar(10) NOT NULL, "amount" decimal NOT NULL, "balance_after" decimal NOT NULL, "created_at" datetime NOT NULL, "round_id" bigint NULL REFERENCES "game_round" ("id") DEFERRABLE INITIALLY DEFERRED, "user_id" bigint NOT NULL REFERENCES "users_user" ("id") DEFERRABLE INITIALLY DEFERRED);
INSERT INTO "new__users_balancetransaction" ("id", "kind", "amount", "balance_after", "created_at", "round_id", "user_id") SELECT "id", "kind", "amount", "balance_after", "created_at", "round_id", NULL FROM "users_balancetransaction";
DROP TABLE "users_balancetransaction";
ALTER TABLE "new__users_balancetransaction" RENAME TO "users_balancetransaction";
CREATE INDEX "users_balancetransaction_created_at_e6e42c0c" ON "users_balancetransaction" ("created_at");
CREATE INDEX "users_balancetransaction_round_id_327d7e20" ON "users_balancetransaction" ("round_id");
CREATE INDEX "users_balancetransaction_user_id_bb0512bc" ON "users_balancetransaction" ("user_id");
--
-- Create constraint users_balancetx_amount_non_zero on model balancetransaction
--
CREATE TABLE "new__users_balancetransaction" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "kind" varchar(10) NOT NULL, "amount" decimal NOT NULL, "balance_after" decimal NOT NULL, "created_at" datetime NOT NULL, "round_id" bigint NULL REFERENCES "game_round" ("id") DEFERRABLE INITIALLY DEFERRED, "user_id" bigint NOT NULL REFERENCES "users_user" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "users_balancetx_amount_non_zero" CHECK (NOT ("amount" = '0')));
INSERT INTO "new__users_balancetransaction" ("id", "kind", "amount", "balance_after", "created_at", "round_id", "user_id") SELECT "id", "kind", "amount", "balance_after", "created_at", "round_id", "user_id" FROM "users_balancetransaction";
DROP TABLE "users_balancetransaction";
ALTER TABLE "new__users_balancetransaction" RENAME TO "users_balancetransaction";
CREATE INDEX "users_balancetransaction_created_at_e6e42c0c" ON "users_balancetransaction" ("created_at");
CREATE INDEX "users_balancetransaction_round_id_327d7e20" ON "users_balancetransaction" ("round_id");
CREATE INDEX "users_balancetransaction_user_id_bb0512bc" ON "users_balancetransaction" ("user_id");
--
-- Create constraint users_balancetx_balance_after_non_negative on model balancetransaction
--
CREATE TABLE "new__users_balancetransaction" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "kind" varchar(10) NOT NULL, "amount" decimal NOT NULL, "balance_after" decimal NOT NULL, "created_at" datetime NOT NULL, "round_id" bigint NULL REFERENCES "game_round" ("id") DEFERRABLE INITIALLY DEFERRED, "user_id" bigint NOT NULL REFERENCES "users_user" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "users_balancetx_amount_non_zero" CHECK (NOT ("amount" = '0')), CONSTRAINT "users_balancetx_balance_after_non_negative" CHECK ("balance_after" >= '0'));
INSERT INTO "new__users_balancetransaction" ("id", "kind", "amount", "balance_after", "created_at", "round_id", "user_id") SELECT "id", "kind", "amount", "balance_after", "created_at", "round_id", "user_id" FROM "users_balancetransaction";
DROP TABLE "users_balancetransaction";
ALTER TABLE "new__users_balancetransaction" RENAME TO "users_balancetransaction";
CREATE INDEX "users_balancetransaction_created_at_e6e42c0c" ON "users_balancetransaction" ("created_at");
CREATE INDEX "users_balancetransaction_round_id_327d7e20" ON "users_balancetransaction" ("round_id");
CREATE INDEX "users_balancetransaction_user_id_bb0512bc" ON "users_balancetransaction" ("user_id");
--
-- Create constraint users_balancetx_kind_valid on model balancetransaction
--
CREATE TABLE "new__users_balancetransaction" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "kind" varchar(10) NOT NULL, "amount" decimal NOT NULL, "balance_after" decimal NOT NULL, "created_at" datetime NOT NULL, "round_id" bigint NULL REFERENCES "game_round" ("id") DEFERRABLE INITIALLY DEFERRED, "user_id" bigint NOT NULL REFERENCES "users_user" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "users_balancetx_amount_non_zero" CHECK (NOT ("amount" = '0')), CONSTRAINT "users_balancetx_balance_after_non_negative" CHECK ("balance_after" >= '0'), CONSTRAINT "users_balancetx_kind_valid" CHECK ("kind" IN ('initial', 'bet', 'payout', 'reload')));
INSERT INTO "new__users_balancetransaction" ("id", "kind", "amount", "balance_after", "created_at", "round_id", "user_id") SELECT "id", "kind", "amount", "balance_after", "created_at", "round_id", "user_id" FROM "users_balancetransaction";
DROP TABLE "users_balancetransaction";
ALTER TABLE "new__users_balancetransaction" RENAME TO "users_balancetransaction";
CREATE INDEX "users_balancetransaction_created_at_e6e42c0c" ON "users_balancetransaction" ("created_at");
CREATE INDEX "users_balancetransaction_round_id_327d7e20" ON "users_balancetransaction" ("round_id");
CREATE INDEX "users_balancetransaction_user_id_bb0512bc" ON "users_balancetransaction" ("user_id");
COMMIT;

-- users.0003_email_unico_sin_condicion
BEGIN;
--
-- Remove constraint users_user_email_ci_unique from model user
--
DROP INDEX "users_user_email_ci_unique";
--
-- Create constraint users_user_email_ci_unique on model user
--
CREATE UNIQUE INDEX "users_user_email_ci_unique" ON "users_user" ((LOWER("email")));
COMMIT;

-- academy.0001_initial
BEGIN;
--
-- Create model Level
--
CREATE TABLE "academy_level" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "number" smallint unsigned NOT NULL UNIQUE CHECK ("number" >= 0), "title" varchar(120) NOT NULL, "slug" varchar(80) NOT NULL UNIQUE, CONSTRAINT "academy_level_number_positive" CHECK ("number" >= 1));
--
-- Create model Lesson
--
CREATE TABLE "academy_lesson" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "order" smallint unsigned NOT NULL CHECK ("order" >= 0), "slug" varchar(80) NOT NULL UNIQUE, "title" varchar(160) NOT NULL, "reading_minutes" smallint unsigned NOT NULL CHECK ("reading_minutes" >= 0), "body" text NOT NULL CHECK ((JSON_VALID("body") OR "body" IS NULL)), "illustration" varchar(60) NOT NULL, "quiz" text NULL CHECK ((JSON_VALID("quiz") OR "quiz" IS NULL)), "level_id" bigint NOT NULL REFERENCES "academy_level" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "academy_lesson_level_order_unique" UNIQUE ("level_id", "order"), CONSTRAINT "academy_lesson_order_positive" CHECK ("order" >= 1), CONSTRAINT "academy_lesson_reading_minutes_positive" CHECK ("reading_minutes" >= 1));
CREATE INDEX "academy_lesson_level_id_78d458ed" ON "academy_lesson" ("level_id");
COMMIT;

-- game.0001_initial
BEGIN;
--
-- Create model Hand
--
CREATE TABLE "game_hand" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "index" smallint unsigned NOT NULL CHECK ("index" >= 0), "cards" text NOT NULL CHECK ((JSON_VALID("cards") OR "cards" IS NULL)), "bet" decimal NOT NULL, "doubled" bool NOT NULL, "outcome" varchar(10) NOT NULL, "payout" decimal NULL);
--
-- Create model GameSession
--
CREATE TABLE "game_gamesession" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "decks" smallint unsigned NOT NULL CHECK ("decks" >= 0), "dealer_hits_soft_17" bool NOT NULL, "blackjack_payout" varchar(3) NOT NULL, "double_after_split" bool NOT NULL, "surrender" bool NOT NULL, "insurance" bool NOT NULL, "max_splits" smallint unsigned NOT NULL CHECK ("max_splits" >= 0), "penetration" real NOT NULL, "min_bet" integer unsigned NOT NULL CHECK ("min_bet" >= 0), "max_bet" integer unsigned NOT NULL CHECK ("max_bet" >= 0), "shoe" text NOT NULL CHECK ((JSON_VALID("shoe") OR "shoe" IS NULL)), "started_at" datetime NOT NULL, "ended_at" datetime NULL, "user_id" bigint NOT NULL REFERENCES "users_user" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model Decision
--
CREATE TABLE "game_decision" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "order" smallint unsigned NOT NULL CHECK ("order" >= 0), "player_total" smallint unsigned NOT NULL CHECK ("player_total" >= 0), "is_soft" bool NOT NULL, "is_pair" bool NOT NULL, "dealer_upcard" smallint unsigned NOT NULL CHECK ("dealer_upcard" >= 0), "action" varchar(10) NOT NULL, "correct_action" varchar(10) NOT NULL, "is_correct" bool NOT NULL, "created_at" datetime NOT NULL, "hand_id" bigint NOT NULL REFERENCES "game_hand" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model Round
--
CREATE TABLE "game_round" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "number" integer unsigned NOT NULL CHECK ("number" >= 0), "status" varchar(12) NOT NULL, "dealer_cards" text NOT NULL CHECK ((JSON_VALID("dealer_cards") OR "dealer_cards" IS NULL)), "insurance_bet" decimal NOT NULL, "net_result" decimal NULL, "running_count_at_start" integer NOT NULL, "created_at" datetime NOT NULL, "settled_at" datetime NULL, "session_id" bigint NOT NULL REFERENCES "game_gamesession" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Add field round to hand
--
CREATE TABLE "new__game_hand" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "index" smallint unsigned NOT NULL CHECK ("index" >= 0), "cards" text NOT NULL CHECK ((JSON_VALID("cards") OR "cards" IS NULL)), "bet" decimal NOT NULL, "doubled" bool NOT NULL, "outcome" varchar(10) NOT NULL, "payout" decimal NULL, "round_id" bigint NOT NULL REFERENCES "game_round" ("id") DEFERRABLE INITIALLY DEFERRED);
INSERT INTO "new__game_hand" ("id", "index", "cards", "bet", "doubled", "outcome", "payout", "round_id") SELECT "id", "index", "cards", "bet", "doubled", "outcome", "payout", NULL FROM "game_hand";
DROP TABLE "game_hand";
ALTER TABLE "new__game_hand" RENAME TO "game_hand";
CREATE INDEX "game_gamesession_user_id_83790ca1" ON "game_gamesession" ("user_id");
CREATE INDEX "game_decision_created_at_d21ec7ed" ON "game_decision" ("created_at");
CREATE INDEX "game_decision_hand_id_6b230020" ON "game_decision" ("hand_id");
CREATE INDEX "game_round_created_at_07470c9f" ON "game_round" ("created_at");
CREATE INDEX "game_round_session_id_df95572b" ON "game_round" ("session_id");
CREATE INDEX "game_hand_round_id_d4f6f95c" ON "game_hand" ("round_id");
--
-- Create constraint game_session_decks_range on model gamesession
--
CREATE TABLE "new__game_gamesession" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "decks" smallint unsigned NOT NULL CHECK ("decks" >= 0), "dealer_hits_soft_17" bool NOT NULL, "blackjack_payout" varchar(3) NOT NULL, "double_after_split" bool NOT NULL, "surrender" bool NOT NULL, "insurance" bool NOT NULL, "max_splits" smallint unsigned NOT NULL CHECK ("max_splits" >= 0), "penetration" real NOT NULL, "min_bet" integer unsigned NOT NULL CHECK ("min_bet" >= 0), "max_bet" integer unsigned NOT NULL CHECK ("max_bet" >= 0), "shoe" text NOT NULL CHECK ((JSON_VALID("shoe") OR "shoe" IS NULL)), "started_at" datetime NOT NULL, "ended_at" datetime NULL, "user_id" bigint NOT NULL REFERENCES "users_user" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "game_session_decks_range" CHECK (("decks" >= 1 AND "decks" <= 8)));
INSERT INTO "new__game_gamesession" ("id", "decks", "dealer_hits_soft_17", "blackjack_payout", "double_after_split", "surrender", "insurance", "max_splits", "penetration", "min_bet", "max_bet", "shoe", "started_at", "ended_at", "user_id") SELECT "id", "decks", "dealer_hits_soft_17", "blackjack_payout", "double_after_split", "surrender", "insurance", "max_splits", "penetration", "min_bet", "max_bet", "shoe", "started_at", "ended_at", "user_id" FROM "game_gamesession";
DROP TABLE "game_gamesession";
ALTER TABLE "new__game_gamesession" RENAME TO "game_gamesession";
CREATE INDEX "game_gamesession_user_id_83790ca1" ON "game_gamesession" ("user_id");
--
-- Create constraint game_session_penetration_range on model gamesession
--
CREATE TABLE "new__game_gamesession" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "decks" smallint unsigned NOT NULL CHECK ("decks" >= 0), "dealer_hits_soft_17" bool NOT NULL, "blackjack_payout" varchar(3) NOT NULL, "double_after_split" bool NOT NULL, "surrender" bool NOT NULL, "insurance" bool NOT NULL, "max_splits" smallint unsigned NOT NULL CHECK ("max_splits" >= 0), "penetration" real NOT NULL, "min_bet" integer unsigned NOT NULL CHECK ("min_bet" >= 0), "max_bet" integer unsigned NOT NULL CHECK ("max_bet" >= 0), "shoe" text NOT NULL CHECK ((JSON_VALID("shoe") OR "shoe" IS NULL)), "started_at" datetime NOT NULL, "ended_at" datetime NULL, "user_id" bigint NOT NULL REFERENCES "users_user" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "game_session_decks_range" CHECK (("decks" >= 1 AND "decks" <= 8)), CONSTRAINT "game_session_penetration_range" CHECK (("penetration" >= 0.5 AND "penetration" <= 0.9)));
INSERT INTO "new__game_gamesession" ("id", "decks", "dealer_hits_soft_17", "blackjack_payout", "double_after_split", "surrender", "insurance", "max_splits", "penetration", "min_bet", "max_bet", "shoe", "started_at", "ended_at", "user_id") SELECT "id", "decks", "dealer_hits_soft_17", "blackjack_payout", "double_after_split", "surrender", "insurance", "max_splits", "penetration", "min_bet", "max_bet", "shoe", "started_at", "ended_at", "user_id" FROM "game_gamesession";
DROP TABLE "game_gamesession";
ALTER TABLE "new__game_gamesession" RENAME TO "game_gamesession";
CREATE INDEX "game_gamesession_user_id_83790ca1" ON "game_gamesession" ("user_id");
--
-- Create constraint game_session_payout_valid on model gamesession
--
CREATE TABLE "new__game_gamesession" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "decks" smallint unsigned NOT NULL CHECK ("decks" >= 0), "dealer_hits_soft_17" bool NOT NULL, "blackjack_payout" varchar(3) NOT NULL, "double_after_split" bool NOT NULL, "surrender" bool NOT NULL, "insurance" bool NOT NULL, "max_splits" smallint unsigned NOT NULL CHECK ("max_splits" >= 0), "penetration" real NOT NULL, "min_bet" integer unsigned NOT NULL CHECK ("min_bet" >= 0), "max_bet" integer unsigned NOT NULL CHECK ("max_bet" >= 0), "shoe" text NOT NULL CHECK ((JSON_VALID("shoe") OR "shoe" IS NULL)), "started_at" datetime NOT NULL, "ended_at" datetime NULL, "user_id" bigint NOT NULL REFERENCES "users_user" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "game_session_decks_range" CHECK (("decks" >= 1 AND "decks" <= 8)), CONSTRAINT "game_session_penetration_range" CHECK (("penetration" >= 0.5 AND "penetration" <= 0.9)), CONSTRAINT "game_session_payout_valid" CHECK ("blackjack_payout" IN ('3:2', '6:5')));
INSERT INTO "new__game_gamesession" ("id", "decks", "dealer_hits_soft_17", "blackjack_payout", "double_after_split", "surrender", "insurance", "max_splits", "penetration", "min_bet", "max_bet", "shoe", "started_at", "ended_at", "user_id") SELECT "id", "decks", "dealer_hits_soft_17", "blackjack_payout", "double_after_split", "surrender", "insurance", "max_splits", "penetration", "min_bet", "max_bet", "shoe", "started_at", "ended_at", "user_id" FROM "game_gamesession";
DROP TABLE "game_gamesession";
ALTER TABLE "new__game_gamesession" RENAME TO "game_gamesession";
CREATE INDEX "game_gamesession_user_id_83790ca1" ON "game_gamesession" ("user_id");
--
-- Create constraint game_session_max_splits_range on model gamesession
--
CREATE TABLE "new__game_gamesession" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "decks" smallint unsigned NOT NULL CHECK ("decks" >= 0), "dealer_hits_soft_17" bool NOT NULL, "blackjack_payout" varchar(3) NOT NULL, "double_after_split" bool NOT NULL, "surrender" bool NOT NULL, "insurance" bool NOT NULL, "max_splits" smallint unsigned NOT NULL CHECK ("max_splits" >= 0), "penetration" real NOT NULL, "min_bet" integer unsigned NOT NULL CHECK ("min_bet" >= 0), "max_bet" integer unsigned NOT NULL CHECK ("max_bet" >= 0), "shoe" text NOT NULL CHECK ((JSON_VALID("shoe") OR "shoe" IS NULL)), "started_at" datetime NOT NULL, "ended_at" datetime NULL, "user_id" bigint NOT NULL REFERENCES "users_user" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "game_session_decks_range" CHECK (("decks" >= 1 AND "decks" <= 8)), CONSTRAINT "game_session_penetration_range" CHECK (("penetration" >= 0.5 AND "penetration" <= 0.9)), CONSTRAINT "game_session_payout_valid" CHECK ("blackjack_payout" IN ('3:2', '6:5')), CONSTRAINT "game_session_max_splits_range" CHECK ("max_splits" <= 4));
INSERT INTO "new__game_gamesession" ("id", "decks", "dealer_hits_soft_17", "blackjack_payout", "double_after_split", "surrender", "insurance", "max_splits", "penetration", "min_bet", "max_bet", "shoe", "started_at", "ended_at", "user_id") SELECT "id", "decks", "dealer_hits_soft_17", "blackjack_payout", "double_after_split", "surrender", "insurance", "max_splits", "penetration", "min_bet", "max_bet", "shoe", "started_at", "ended_at", "user_id" FROM "game_gamesession";
DROP TABLE "game_gamesession";
ALTER TABLE "new__game_gamesession" RENAME TO "game_gamesession";
CREATE INDEX "game_gamesession_user_id_83790ca1" ON "game_gamesession" ("user_id");
--
-- Create constraint game_session_min_bet_positive on model gamesession
--
CREATE TABLE "new__game_gamesession" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "decks" smallint unsigned NOT NULL CHECK ("decks" >= 0), "dealer_hits_soft_17" bool NOT NULL, "blackjack_payout" varchar(3) NOT NULL, "double_after_split" bool NOT NULL, "surrender" bool NOT NULL, "insurance" bool NOT NULL, "max_splits" smallint unsigned NOT NULL CHECK ("max_splits" >= 0), "penetration" real NOT NULL, "min_bet" integer unsigned NOT NULL CHECK ("min_bet" >= 0), "max_bet" integer unsigned NOT NULL CHECK ("max_bet" >= 0), "shoe" text NOT NULL CHECK ((JSON_VALID("shoe") OR "shoe" IS NULL)), "started_at" datetime NOT NULL, "ended_at" datetime NULL, "user_id" bigint NOT NULL REFERENCES "users_user" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "game_session_decks_range" CHECK (("decks" >= 1 AND "decks" <= 8)), CONSTRAINT "game_session_penetration_range" CHECK (("penetration" >= 0.5 AND "penetration" <= 0.9)), CONSTRAINT "game_session_payout_valid" CHECK ("blackjack_payout" IN ('3:2', '6:5')), CONSTRAINT "game_session_max_splits_range" CHECK ("max_splits" <= 4), CONSTRAINT "game_session_min_bet_positive" CHECK ("min_bet" >= 1));
INSERT INTO "new__game_gamesession" ("id", "decks", "dealer_hits_soft_17", "blackjack_payout", "double_after_split", "surrender", "insurance", "max_splits", "penetration", "min_bet", "max_bet", "shoe", "started_at", "ended_at", "user_id") SELECT "id", "decks", "dealer_hits_soft_17", "blackjack_payout", "double_after_split", "surrender", "insurance", "max_splits", "penetration", "min_bet", "max_bet", "shoe", "started_at", "ended_at", "user_id" FROM "game_gamesession";
DROP TABLE "game_gamesession";
ALTER TABLE "new__game_gamesession" RENAME TO "game_gamesession";
CREATE INDEX "game_gamesession_user_id_83790ca1" ON "game_gamesession" ("user_id");
--
-- Create constraint game_session_max_bet_gte_min on model gamesession
--
CREATE TABLE "new__game_gamesession" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "decks" smallint unsigned NOT NULL CHECK ("decks" >= 0), "dealer_hits_soft_17" bool NOT NULL, "blackjack_payout" varchar(3) NOT NULL, "double_after_split" bool NOT NULL, "surrender" bool NOT NULL, "insurance" bool NOT NULL, "max_splits" smallint unsigned NOT NULL CHECK ("max_splits" >= 0), "penetration" real NOT NULL, "min_bet" integer unsigned NOT NULL CHECK ("min_bet" >= 0), "max_bet" integer unsigned NOT NULL CHECK ("max_bet" >= 0), "shoe" text NOT NULL CHECK ((JSON_VALID("shoe") OR "shoe" IS NULL)), "started_at" datetime NOT NULL, "ended_at" datetime NULL, "user_id" bigint NOT NULL REFERENCES "users_user" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "game_session_decks_range" CHECK (("decks" >= 1 AND "decks" <= 8)), CONSTRAINT "game_session_penetration_range" CHECK (("penetration" >= 0.5 AND "penetration" <= 0.9)), CONSTRAINT "game_session_payout_valid" CHECK ("blackjack_payout" IN ('3:2', '6:5')), CONSTRAINT "game_session_max_splits_range" CHECK ("max_splits" <= 4), CONSTRAINT "game_session_min_bet_positive" CHECK ("min_bet" >= 1), CONSTRAINT "game_session_max_bet_gte_min" CHECK ("max_bet" >= ("min_bet")));
INSERT INTO "new__game_gamesession" ("id", "decks", "dealer_hits_soft_17", "blackjack_payout", "double_after_split", "surrender", "insurance", "max_splits", "penetration", "min_bet", "max_bet", "shoe", "started_at", "ended_at", "user_id") SELECT "id", "decks", "dealer_hits_soft_17", "blackjack_payout", "double_after_split", "surrender", "insurance", "max_splits", "penetration", "min_bet", "max_bet", "shoe", "started_at", "ended_at", "user_id" FROM "game_gamesession";
DROP TABLE "game_gamesession";
ALTER TABLE "new__game_gamesession" RENAME TO "game_gamesession";
CREATE INDEX "game_gamesession_user_id_83790ca1" ON "game_gamesession" ("user_id");
--
-- Create index game_decision_situation_idx on field(s) player_total, is_soft, is_pair, dealer_upcard of model decision
--
CREATE INDEX "game_decision_situation_idx" ON "game_decision" ("player_total", "is_soft", "is_pair", "dealer_upcard");
--
-- Create constraint game_decision_hand_order_unique on model decision
--
CREATE TABLE "new__game_decision" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "order" smallint unsigned NOT NULL CHECK ("order" >= 0), "player_total" smallint unsigned NOT NULL CHECK ("player_total" >= 0), "is_soft" bool NOT NULL, "is_pair" bool NOT NULL, "dealer_upcard" smallint unsigned NOT NULL CHECK ("dealer_upcard" >= 0), "action" varchar(10) NOT NULL, "correct_action" varchar(10) NOT NULL, "is_correct" bool NOT NULL, "created_at" datetime NOT NULL, "hand_id" bigint NOT NULL REFERENCES "game_hand" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "game_decision_hand_order_unique" UNIQUE ("hand_id", "order"));
INSERT INTO "new__game_decision" ("id", "order", "player_total", "is_soft", "is_pair", "dealer_upcard", "action", "correct_action", "is_correct", "created_at", "hand_id") SELECT "id", "order", "player_total", "is_soft", "is_pair", "dealer_upcard", "action", "correct_action", "is_correct", "created_at", "hand_id" FROM "game_decision";
DROP TABLE "game_decision";
ALTER TABLE "new__game_decision" RENAME TO "game_decision";
CREATE INDEX "game_decision_created_at_d21ec7ed" ON "game_decision" ("created_at");
CREATE INDEX "game_decision_hand_id_6b230020" ON "game_decision" ("hand_id");
CREATE INDEX "game_decision_situation_idx" ON "game_decision" ("player_total", "is_soft", "is_pair", "dealer_upcard");
--
-- Create constraint game_decision_order_positive on model decision
--
CREATE TABLE "new__game_decision" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "order" smallint unsigned NOT NULL CHECK ("order" >= 0), "player_total" smallint unsigned NOT NULL CHECK ("player_total" >= 0), "is_soft" bool NOT NULL, "is_pair" bool NOT NULL, "dealer_upcard" smallint unsigned NOT NULL CHECK ("dealer_upcard" >= 0), "action" varchar(10) NOT NULL, "correct_action" varchar(10) NOT NULL, "is_correct" bool NOT NULL, "created_at" datetime NOT NULL, "hand_id" bigint NOT NULL REFERENCES "game_hand" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "game_decision_hand_order_unique" UNIQUE ("hand_id", "order"), CONSTRAINT "game_decision_order_positive" CHECK ("order" >= 1));
INSERT INTO "new__game_decision" ("id", "order", "player_total", "is_soft", "is_pair", "dealer_upcard", "action", "correct_action", "is_correct", "created_at", "hand_id") SELECT "id", "order", "player_total", "is_soft", "is_pair", "dealer_upcard", "action", "correct_action", "is_correct", "created_at", "hand_id" FROM "game_decision";
DROP TABLE "game_decision";
ALTER TABLE "new__game_decision" RENAME TO "game_decision";
CREATE INDEX "game_decision_created_at_d21ec7ed" ON "game_decision" ("created_at");
CREATE INDEX "game_decision_hand_id_6b230020" ON "game_decision" ("hand_id");
CREATE INDEX "game_decision_situation_idx" ON "game_decision" ("player_total", "is_soft", "is_pair", "dealer_upcard");
--
-- Create constraint game_decision_player_total_range on model decision
--
CREATE TABLE "new__game_decision" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "order" smallint unsigned NOT NULL CHECK ("order" >= 0), "player_total" smallint unsigned NOT NULL CHECK ("player_total" >= 0), "is_soft" bool NOT NULL, "is_pair" bool NOT NULL, "dealer_upcard" smallint unsigned NOT NULL CHECK ("dealer_upcard" >= 0), "action" varchar(10) NOT NULL, "correct_action" varchar(10) NOT NULL, "is_correct" bool NOT NULL, "created_at" datetime NOT NULL, "hand_id" bigint NOT NULL REFERENCES "game_hand" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "game_decision_hand_order_unique" UNIQUE ("hand_id", "order"), CONSTRAINT "game_decision_order_positive" CHECK ("order" >= 1), CONSTRAINT "game_decision_player_total_range" CHECK (("player_total" >= 2 AND "player_total" <= 21)));
INSERT INTO "new__game_decision" ("id", "order", "player_total", "is_soft", "is_pair", "dealer_upcard", "action", "correct_action", "is_correct", "created_at", "hand_id") SELECT "id", "order", "player_total", "is_soft", "is_pair", "dealer_upcard", "action", "correct_action", "is_correct", "created_at", "hand_id" FROM "game_decision";
DROP TABLE "game_decision";
ALTER TABLE "new__game_decision" RENAME TO "game_decision";
CREATE INDEX "game_decision_created_at_d21ec7ed" ON "game_decision" ("created_at");
CREATE INDEX "game_decision_hand_id_6b230020" ON "game_decision" ("hand_id");
CREATE INDEX "game_decision_situation_idx" ON "game_decision" ("player_total", "is_soft", "is_pair", "dealer_upcard");
--
-- Create constraint game_decision_dealer_upcard_range on model decision
--
CREATE TABLE "new__game_decision" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "order" smallint unsigned NOT NULL CHECK ("order" >= 0), "player_total" smallint unsigned NOT NULL CHECK ("player_total" >= 0), "is_soft" bool NOT NULL, "is_pair" bool NOT NULL, "dealer_upcard" smallint unsigned NOT NULL CHECK ("dealer_upcard" >= 0), "action" varchar(10) NOT NULL, "correct_action" varchar(10) NOT NULL, "is_correct" bool NOT NULL, "created_at" datetime NOT NULL, "hand_id" bigint NOT NULL REFERENCES "game_hand" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "game_decision_hand_order_unique" UNIQUE ("hand_id", "order"), CONSTRAINT "game_decision_order_positive" CHECK ("order" >= 1), CONSTRAINT "game_decision_player_total_range" CHECK (("player_total" >= 2 AND "player_total" <= 21)), CONSTRAINT "game_decision_dealer_upcard_range" CHECK (("dealer_upcard" >= 2 AND "dealer_upcard" <= 11)));
INSERT INTO "new__game_decision" ("id", "order", "player_total", "is_soft", "is_pair", "dealer_upcard", "action", "correct_action", "is_correct", "created_at", "hand_id") SELECT "id", "order", "player_total", "is_soft", "is_pair", "dealer_upcard", "action", "correct_action", "is_correct", "created_at", "hand_id" FROM "game_decision";
DROP TABLE "game_decision";
ALTER TABLE "new__game_decision" RENAME TO "game_decision";
CREATE INDEX "game_decision_created_at_d21ec7ed" ON "game_decision" ("created_at");
CREATE INDEX "game_decision_hand_id_6b230020" ON "game_decision" ("hand_id");
CREATE INDEX "game_decision_situation_idx" ON "game_decision" ("player_total", "is_soft", "is_pair", "dealer_upcard");
--
-- Create constraint game_decision_action_valid on model decision
--
CREATE TABLE "new__game_decision" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "order" smallint unsigned NOT NULL CHECK ("order" >= 0), "player_total" smallint unsigned NOT NULL CHECK ("player_total" >= 0), "is_soft" bool NOT NULL, "is_pair" bool NOT NULL, "dealer_upcard" smallint unsigned NOT NULL CHECK ("dealer_upcard" >= 0), "action" varchar(10) NOT NULL, "correct_action" varchar(10) NOT NULL, "is_correct" bool NOT NULL, "created_at" datetime NOT NULL, "hand_id" bigint NOT NULL REFERENCES "game_hand" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "game_decision_hand_order_unique" UNIQUE ("hand_id", "order"), CONSTRAINT "game_decision_order_positive" CHECK ("order" >= 1), CONSTRAINT "game_decision_player_total_range" CHECK (("player_total" >= 2 AND "player_total" <= 21)), CONSTRAINT "game_decision_dealer_upcard_range" CHECK (("dealer_upcard" >= 2 AND "dealer_upcard" <= 11)), CONSTRAINT "game_decision_action_valid" CHECK ("action" IN ('hit', 'stand', 'double', 'split', 'surrender')));
INSERT INTO "new__game_decision" ("id", "order", "player_total", "is_soft", "is_pair", "dealer_upcard", "action", "correct_action", "is_correct", "created_at", "hand_id") SELECT "id", "order", "player_total", "is_soft", "is_pair", "dealer_upcard", "action", "correct_action", "is_correct", "created_at", "hand_id" FROM "game_decision";
DROP TABLE "game_decision";
ALTER TABLE "new__game_decision" RENAME TO "game_decision";
CREATE INDEX "game_decision_created_at_d21ec7ed" ON "game_decision" ("created_at");
CREATE INDEX "game_decision_hand_id_6b230020" ON "game_decision" ("hand_id");
CREATE INDEX "game_decision_situation_idx" ON "game_decision" ("player_total", "is_soft", "is_pair", "dealer_upcard");
--
-- Create constraint game_decision_correct_action_valid on model decision
--
CREATE TABLE "new__game_decision" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "order" smallint unsigned NOT NULL CHECK ("order" >= 0), "player_total" smallint unsigned NOT NULL CHECK ("player_total" >= 0), "is_soft" bool NOT NULL, "is_pair" bool NOT NULL, "dealer_upcard" smallint unsigned NOT NULL CHECK ("dealer_upcard" >= 0), "action" varchar(10) NOT NULL, "correct_action" varchar(10) NOT NULL, "is_correct" bool NOT NULL, "created_at" datetime NOT NULL, "hand_id" bigint NOT NULL REFERENCES "game_hand" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "game_decision_hand_order_unique" UNIQUE ("hand_id", "order"), CONSTRAINT "game_decision_order_positive" CHECK ("order" >= 1), CONSTRAINT "game_decision_player_total_range" CHECK (("player_total" >= 2 AND "player_total" <= 21)), CONSTRAINT "game_decision_dealer_upcard_range" CHECK (("dealer_upcard" >= 2 AND "dealer_upcard" <= 11)), CONSTRAINT "game_decision_action_valid" CHECK ("action" IN ('hit', 'stand', 'double', 'split', 'surrender')), CONSTRAINT "game_decision_correct_action_valid" CHECK ("correct_action" IN ('hit', 'stand', 'double', 'split', 'surrender')));
INSERT INTO "new__game_decision" ("id", "order", "player_total", "is_soft", "is_pair", "dealer_upcard", "action", "correct_action", "is_correct", "created_at", "hand_id") SELECT "id", "order", "player_total", "is_soft", "is_pair", "dealer_upcard", "action", "correct_action", "is_correct", "created_at", "hand_id" FROM "game_decision";
DROP TABLE "game_decision";
ALTER TABLE "new__game_decision" RENAME TO "game_decision";
CREATE INDEX "game_decision_created_at_d21ec7ed" ON "game_decision" ("created_at");
CREATE INDEX "game_decision_hand_id_6b230020" ON "game_decision" ("hand_id");
CREATE INDEX "game_decision_situation_idx" ON "game_decision" ("player_total", "is_soft", "is_pair", "dealer_upcard");
--
-- Create constraint game_decision_is_correct_consistent on model decision
--
CREATE TABLE "new__game_decision" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "order" smallint unsigned NOT NULL CHECK ("order" >= 0), "player_total" smallint unsigned NOT NULL CHECK ("player_total" >= 0), "is_soft" bool NOT NULL, "is_pair" bool NOT NULL, "dealer_upcard" smallint unsigned NOT NULL CHECK ("dealer_upcard" >= 0), "action" varchar(10) NOT NULL, "correct_action" varchar(10) NOT NULL, "is_correct" bool NOT NULL, "created_at" datetime NOT NULL, "hand_id" bigint NOT NULL REFERENCES "game_hand" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "game_decision_hand_order_unique" UNIQUE ("hand_id", "order"), CONSTRAINT "game_decision_order_positive" CHECK ("order" >= 1), CONSTRAINT "game_decision_player_total_range" CHECK (("player_total" >= 2 AND "player_total" <= 21)), CONSTRAINT "game_decision_dealer_upcard_range" CHECK (("dealer_upcard" >= 2 AND "dealer_upcard" <= 11)), CONSTRAINT "game_decision_action_valid" CHECK ("action" IN ('hit', 'stand', 'double', 'split', 'surrender')), CONSTRAINT "game_decision_correct_action_valid" CHECK ("correct_action" IN ('hit', 'stand', 'double', 'split', 'surrender')), CONSTRAINT "game_decision_is_correct_consistent" CHECK ((("action" = ("correct_action") AND "is_correct" = 1) OR ("is_correct" = 0 AND NOT ("action" = ("correct_action"))))));
INSERT INTO "new__game_decision" ("id", "order", "player_total", "is_soft", "is_pair", "dealer_upcard", "action", "correct_action", "is_correct", "created_at", "hand_id") SELECT "id", "order", "player_total", "is_soft", "is_pair", "dealer_upcard", "action", "correct_action", "is_correct", "created_at", "hand_id" FROM "game_decision";
DROP TABLE "game_decision";
ALTER TABLE "new__game_decision" RENAME TO "game_decision";
CREATE INDEX "game_decision_created_at_d21ec7ed" ON "game_decision" ("created_at");
CREATE INDEX "game_decision_hand_id_6b230020" ON "game_decision" ("hand_id");
CREATE INDEX "game_decision_situation_idx" ON "game_decision" ("player_total", "is_soft", "is_pair", "dealer_upcard");
--
-- Create constraint game_round_session_number_unique on model round
--
CREATE TABLE "new__game_round" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "number" integer unsigned NOT NULL CHECK ("number" >= 0), "status" varchar(12) NOT NULL, "dealer_cards" text NOT NULL CHECK ((JSON_VALID("dealer_cards") OR "dealer_cards" IS NULL)), "insurance_bet" decimal NOT NULL, "net_result" decimal NULL, "running_count_at_start" integer NOT NULL, "created_at" datetime NOT NULL, "settled_at" datetime NULL, "session_id" bigint NOT NULL REFERENCES "game_gamesession" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "game_round_session_number_unique" UNIQUE ("session_id", "number"));
INSERT INTO "new__game_round" ("id", "number", "status", "dealer_cards", "insurance_bet", "net_result", "running_count_at_start", "created_at", "settled_at", "session_id") SELECT "id", "number", "status", "dealer_cards", "insurance_bet", "net_result", "running_count_at_start", "created_at", "settled_at", "session_id" FROM "game_round";
DROP TABLE "game_round";
ALTER TABLE "new__game_round" RENAME TO "game_round";
CREATE INDEX "game_round_created_at_07470c9f" ON "game_round" ("created_at");
CREATE INDEX "game_round_session_id_df95572b" ON "game_round" ("session_id");
--
-- Create constraint game_round_number_positive on model round
--
CREATE TABLE "new__game_round" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "number" integer unsigned NOT NULL CHECK ("number" >= 0), "status" varchar(12) NOT NULL, "dealer_cards" text NOT NULL CHECK ((JSON_VALID("dealer_cards") OR "dealer_cards" IS NULL)), "insurance_bet" decimal NOT NULL, "net_result" decimal NULL, "running_count_at_start" integer NOT NULL, "created_at" datetime NOT NULL, "settled_at" datetime NULL, "session_id" bigint NOT NULL REFERENCES "game_gamesession" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "game_round_session_number_unique" UNIQUE ("session_id", "number"), CONSTRAINT "game_round_number_positive" CHECK ("number" >= 1));
INSERT INTO "new__game_round" ("id", "number", "status", "dealer_cards", "insurance_bet", "net_result", "running_count_at_start", "created_at", "settled_at", "session_id") SELECT "id", "number", "status", "dealer_cards", "insurance_bet", "net_result", "running_count_at_start", "created_at", "settled_at", "session_id" FROM "game_round";
DROP TABLE "game_round";
ALTER TABLE "new__game_round" RENAME TO "game_round";
CREATE INDEX "game_round_created_at_07470c9f" ON "game_round" ("created_at");
CREATE INDEX "game_round_session_id_df95572b" ON "game_round" ("session_id");
--
-- Create constraint game_round_insurance_non_negative on model round
--
CREATE TABLE "new__game_round" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "number" integer unsigned NOT NULL CHECK ("number" >= 0), "status" varchar(12) NOT NULL, "dealer_cards" text NOT NULL CHECK ((JSON_VALID("dealer_cards") OR "dealer_cards" IS NULL)), "insurance_bet" decimal NOT NULL, "net_result" decimal NULL, "running_count_at_start" integer NOT NULL, "created_at" datetime NOT NULL, "settled_at" datetime NULL, "session_id" bigint NOT NULL REFERENCES "game_gamesession" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "game_round_session_number_unique" UNIQUE ("session_id", "number"), CONSTRAINT "game_round_number_positive" CHECK ("number" >= 1), CONSTRAINT "game_round_insurance_non_negative" CHECK ("insurance_bet" >= '0'));
INSERT INTO "new__game_round" ("id", "number", "status", "dealer_cards", "insurance_bet", "net_result", "running_count_at_start", "created_at", "settled_at", "session_id") SELECT "id", "number", "status", "dealer_cards", "insurance_bet", "net_result", "running_count_at_start", "created_at", "settled_at", "session_id" FROM "game_round";
DROP TABLE "game_round";
ALTER TABLE "new__game_round" RENAME TO "game_round";
CREATE INDEX "game_round_created_at_07470c9f" ON "game_round" ("created_at");
CREATE INDEX "game_round_session_id_df95572b" ON "game_round" ("session_id");
--
-- Create constraint game_round_status_valid on model round
--
CREATE TABLE "new__game_round" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "number" integer unsigned NOT NULL CHECK ("number" >= 0), "status" varchar(12) NOT NULL, "dealer_cards" text NOT NULL CHECK ((JSON_VALID("dealer_cards") OR "dealer_cards" IS NULL)), "insurance_bet" decimal NOT NULL, "net_result" decimal NULL, "running_count_at_start" integer NOT NULL, "created_at" datetime NOT NULL, "settled_at" datetime NULL, "session_id" bigint NOT NULL REFERENCES "game_gamesession" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "game_round_session_number_unique" UNIQUE ("session_id", "number"), CONSTRAINT "game_round_number_positive" CHECK ("number" >= 1), CONSTRAINT "game_round_insurance_non_negative" CHECK ("insurance_bet" >= '0'), CONSTRAINT "game_round_status_valid" CHECK ("status" IN ('in_progress', 'settled')));
INSERT INTO "new__game_round" ("id", "number", "status", "dealer_cards", "insurance_bet", "net_result", "running_count_at_start", "created_at", "settled_at", "session_id") SELECT "id", "number", "status", "dealer_cards", "insurance_bet", "net_result", "running_count_at_start", "created_at", "settled_at", "session_id" FROM "game_round";
DROP TABLE "game_round";
ALTER TABLE "new__game_round" RENAME TO "game_round";
CREATE INDEX "game_round_created_at_07470c9f" ON "game_round" ("created_at");
CREATE INDEX "game_round_session_id_df95572b" ON "game_round" ("session_id");
--
-- Create constraint game_hand_round_index_unique on model hand
--
CREATE TABLE "new__game_hand" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "index" smallint unsigned NOT NULL CHECK ("index" >= 0), "cards" text NOT NULL CHECK ((JSON_VALID("cards") OR "cards" IS NULL)), "bet" decimal NOT NULL, "doubled" bool NOT NULL, "outcome" varchar(10) NOT NULL, "payout" decimal NULL, "round_id" bigint NOT NULL REFERENCES "game_round" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "game_hand_round_index_unique" UNIQUE ("round_id", "index"));
INSERT INTO "new__game_hand" ("id", "index", "cards", "bet", "doubled", "outcome", "payout", "round_id") SELECT "id", "index", "cards", "bet", "doubled", "outcome", "payout", "round_id" FROM "game_hand";
DROP TABLE "game_hand";
ALTER TABLE "new__game_hand" RENAME TO "game_hand";
CREATE INDEX "game_hand_round_id_d4f6f95c" ON "game_hand" ("round_id");
--
-- Create constraint game_hand_bet_positive on model hand
--
CREATE TABLE "new__game_hand" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "index" smallint unsigned NOT NULL CHECK ("index" >= 0), "cards" text NOT NULL CHECK ((JSON_VALID("cards") OR "cards" IS NULL)), "bet" decimal NOT NULL, "doubled" bool NOT NULL, "outcome" varchar(10) NOT NULL, "payout" decimal NULL, "round_id" bigint NOT NULL REFERENCES "game_round" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "game_hand_round_index_unique" UNIQUE ("round_id", "index"), CONSTRAINT "game_hand_bet_positive" CHECK ("bet" > '0'));
INSERT INTO "new__game_hand" ("id", "index", "cards", "bet", "doubled", "outcome", "payout", "round_id") SELECT "id", "index", "cards", "bet", "doubled", "outcome", "payout", "round_id" FROM "game_hand";
DROP TABLE "game_hand";
ALTER TABLE "new__game_hand" RENAME TO "game_hand";
CREATE INDEX "game_hand_round_id_d4f6f95c" ON "game_hand" ("round_id");
--
-- Create constraint game_hand_outcome_valid on model hand
--
CREATE TABLE "new__game_hand" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "index" smallint unsigned NOT NULL CHECK ("index" >= 0), "cards" text NOT NULL CHECK ((JSON_VALID("cards") OR "cards" IS NULL)), "bet" decimal NOT NULL, "doubled" bool NOT NULL, "outcome" varchar(10) NOT NULL, "payout" decimal NULL, "round_id" bigint NOT NULL REFERENCES "game_round" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "game_hand_round_index_unique" UNIQUE ("round_id", "index"), CONSTRAINT "game_hand_bet_positive" CHECK ("bet" > '0'), CONSTRAINT "game_hand_outcome_valid" CHECK ("outcome" IN ('pending', 'win', 'lose', 'push', 'blackjack', 'surrender', 'bust')));
INSERT INTO "new__game_hand" ("id", "index", "cards", "bet", "doubled", "outcome", "payout", "round_id") SELECT "id", "index", "cards", "bet", "doubled", "outcome", "payout", "round_id" FROM "game_hand";
DROP TABLE "game_hand";
ALTER TABLE "new__game_hand" RENAME TO "game_hand";
CREATE INDEX "game_hand_round_id_d4f6f95c" ON "game_hand" ("round_id");
COMMIT;

-- game.0002_round_engine_state_and_early_surrender
BEGIN;
--
-- Add field engine_state to round
--
CREATE TABLE "new__game_round" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "engine_state" text NOT NULL CHECK ((JSON_VALID("engine_state") OR "engine_state" IS NULL)), "number" integer unsigned NOT NULL CHECK ("number" >= 0), "status" varchar(12) NOT NULL, "dealer_cards" text NOT NULL CHECK ((JSON_VALID("dealer_cards") OR "dealer_cards" IS NULL)), "insurance_bet" decimal NOT NULL, "net_result" decimal NULL, "running_count_at_start" integer NOT NULL, "created_at" datetime NOT NULL, "settled_at" datetime NULL, "session_id" bigint NOT NULL REFERENCES "game_gamesession" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "game_round_session_number_unique" UNIQUE ("session_id", "number"), CONSTRAINT "game_round_number_positive" CHECK ("number" >= 1), CONSTRAINT "game_round_insurance_non_negative" CHECK ("insurance_bet" >= '0'), CONSTRAINT "game_round_status_valid" CHECK ("status" IN ('in_progress', 'settled')));
INSERT INTO "new__game_round" ("id", "number", "status", "dealer_cards", "insurance_bet", "net_result", "running_count_at_start", "created_at", "settled_at", "session_id", "engine_state") SELECT "id", "number", "status", "dealer_cards", "insurance_bet", "net_result", "running_count_at_start", "created_at", "settled_at", "session_id", '{}' FROM "game_round";
DROP TABLE "game_round";
ALTER TABLE "new__game_round" RENAME TO "game_round";
CREATE INDEX "game_round_created_at_07470c9f" ON "game_round" ("created_at");
CREATE INDEX "game_round_session_id_df95572b" ON "game_round" ("session_id");
--
-- Alter field surrender on gamesession
--
CREATE TABLE "new__game_gamesession" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "decks" smallint unsigned NOT NULL CHECK ("decks" >= 0), "dealer_hits_soft_17" bool NOT NULL, "blackjack_payout" varchar(3) NOT NULL, "double_after_split" bool NOT NULL, "insurance" bool NOT NULL, "max_splits" smallint unsigned NOT NULL CHECK ("max_splits" >= 0), "penetration" real NOT NULL, "min_bet" integer unsigned NOT NULL CHECK ("min_bet" >= 0), "max_bet" integer unsigned NOT NULL CHECK ("max_bet" >= 0), "shoe" text NOT NULL CHECK ((JSON_VALID("shoe") OR "shoe" IS NULL)), "started_at" datetime NOT NULL, "ended_at" datetime NULL, "user_id" bigint NOT NULL REFERENCES "users_user" ("id") DEFERRABLE INITIALLY DEFERRED, "surrender" bool NOT NULL, CONSTRAINT "game_session_decks_range" CHECK (("decks" >= 1 AND "decks" <= 8)), CONSTRAINT "game_session_penetration_range" CHECK (("penetration" >= 0.5 AND "penetration" <= 0.9)), CONSTRAINT "game_session_payout_valid" CHECK ("blackjack_payout" IN ('3:2', '6:5')), CONSTRAINT "game_session_max_splits_range" CHECK ("max_splits" <= 4), CONSTRAINT "game_session_min_bet_positive" CHECK ("min_bet" >= 1), CONSTRAINT "game_session_max_bet_gte_min" CHECK ("max_bet" >= ("min_bet")));
INSERT INTO "new__game_gamesession" ("id", "decks", "dealer_hits_soft_17", "blackjack_payout", "double_after_split", "insurance", "max_splits", "penetration", "min_bet", "max_bet", "shoe", "started_at", "ended_at", "user_id", "surrender") SELECT "id", "decks", "dealer_hits_soft_17", "blackjack_payout", "double_after_split", "insurance", "max_splits", "penetration", "min_bet", "max_bet", "shoe", "started_at", "ended_at", "user_id", "surrender" FROM "game_gamesession";
DROP TABLE "game_gamesession";
ALTER TABLE "new__game_gamesession" RENAME TO "game_gamesession";
CREATE INDEX "game_gamesession_user_id_83790ca1" ON "game_gamesession" ("user_id");
COMMIT;

-- game.0003_surrender_modes
BEGIN;
--
-- Add field surrender_mode to gamesession
--
CREATE TABLE "new__game_gamesession" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "surrender_mode" varchar(5) NOT NULL, "decks" smallint unsigned NOT NULL CHECK ("decks" >= 0), "dealer_hits_soft_17" bool NOT NULL, "blackjack_payout" varchar(3) NOT NULL, "double_after_split" bool NOT NULL, "surrender" bool NOT NULL, "insurance" bool NOT NULL, "max_splits" smallint unsigned NOT NULL CHECK ("max_splits" >= 0), "penetration" real NOT NULL, "min_bet" integer unsigned NOT NULL CHECK ("min_bet" >= 0), "max_bet" integer unsigned NOT NULL CHECK ("max_bet" >= 0), "shoe" text NOT NULL CHECK ((JSON_VALID("shoe") OR "shoe" IS NULL)), "started_at" datetime NOT NULL, "ended_at" datetime NULL, "user_id" bigint NOT NULL REFERENCES "users_user" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "game_session_decks_range" CHECK (("decks" >= 1 AND "decks" <= 8)), CONSTRAINT "game_session_penetration_range" CHECK (("penetration" >= 0.5 AND "penetration" <= 0.9)), CONSTRAINT "game_session_payout_valid" CHECK ("blackjack_payout" IN ('3:2', '6:5')), CONSTRAINT "game_session_max_splits_range" CHECK ("max_splits" <= 4), CONSTRAINT "game_session_min_bet_positive" CHECK ("min_bet" >= 1), CONSTRAINT "game_session_max_bet_gte_min" CHECK ("max_bet" >= ("min_bet")));
INSERT INTO "new__game_gamesession" ("id", "decks", "dealer_hits_soft_17", "blackjack_payout", "double_after_split", "surrender", "insurance", "max_splits", "penetration", "min_bet", "max_bet", "shoe", "started_at", "ended_at", "user_id", "surrender_mode") SELECT "id", "decks", "dealer_hits_soft_17", "blackjack_payout", "double_after_split", "surrender", "insurance", "max_splits", "penetration", "min_bet", "max_bet", "shoe", "started_at", "ended_at", "user_id", 'early' FROM "game_gamesession";
DROP TABLE "game_gamesession";
ALTER TABLE "new__game_gamesession" RENAME TO "game_gamesession";
CREATE INDEX "game_gamesession_user_id_83790ca1" ON "game_gamesession" ("user_id");
--
-- Raw Python operation
--
-- THIS OPERATION CANNOT BE WRITTEN AS SQL
--
-- Remove field surrender from gamesession
--
ALTER TABLE "game_gamesession" DROP COLUMN "surrender";
--
-- Rename field surrender_mode on gamesession to surrender
--
ALTER TABLE "game_gamesession" RENAME COLUMN "surrender_mode" TO "surrender";
--
-- Alter field surrender on gamesession
--
-- (no-op)
--
-- Create constraint game_session_surrender_valid on model gamesession
--
CREATE TABLE "new__game_gamesession" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "decks" smallint unsigned NOT NULL CHECK ("decks" >= 0), "dealer_hits_soft_17" bool NOT NULL, "blackjack_payout" varchar(3) NOT NULL, "double_after_split" bool NOT NULL, "insurance" bool NOT NULL, "max_splits" smallint unsigned NOT NULL CHECK ("max_splits" >= 0), "penetration" real NOT NULL, "min_bet" integer unsigned NOT NULL CHECK ("min_bet" >= 0), "max_bet" integer unsigned NOT NULL CHECK ("max_bet" >= 0), "shoe" text NOT NULL CHECK ((JSON_VALID("shoe") OR "shoe" IS NULL)), "started_at" datetime NOT NULL, "ended_at" datetime NULL, "user_id" bigint NOT NULL REFERENCES "users_user" ("id") DEFERRABLE INITIALLY DEFERRED, "surrender" varchar(5) NOT NULL, CONSTRAINT "game_session_decks_range" CHECK (("decks" >= 1 AND "decks" <= 8)), CONSTRAINT "game_session_penetration_range" CHECK (("penetration" >= 0.5 AND "penetration" <= 0.9)), CONSTRAINT "game_session_payout_valid" CHECK ("blackjack_payout" IN ('3:2', '6:5')), CONSTRAINT "game_session_max_splits_range" CHECK ("max_splits" <= 4), CONSTRAINT "game_session_min_bet_positive" CHECK ("min_bet" >= 1), CONSTRAINT "game_session_max_bet_gte_min" CHECK ("max_bet" >= ("min_bet")), CONSTRAINT "game_session_surrender_valid" CHECK ("surrender" IN ('none', 'early', 'late')));
INSERT INTO "new__game_gamesession" ("id", "decks", "dealer_hits_soft_17", "blackjack_payout", "double_after_split", "insurance", "max_splits", "penetration", "min_bet", "max_bet", "shoe", "started_at", "ended_at", "user_id", "surrender") SELECT "id", "decks", "dealer_hits_soft_17", "blackjack_payout", "double_after_split", "insurance", "max_splits", "penetration", "min_bet", "max_bet", "shoe", "started_at", "ended_at", "user_id", "surrender" FROM "game_gamesession";
DROP TABLE "game_gamesession";
ALTER TABLE "new__game_gamesession" RENAME TO "game_gamesession";
CREATE INDEX "game_gamesession_user_id_83790ca1" ON "game_gamesession" ("user_id");
COMMIT;

-- training.0001_initial
BEGIN;
--
-- Create model TrainingSession
--
CREATE TABLE "training_trainingsession" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "mode" varchar(20) NOT NULL, "settings" text NOT NULL CHECK ((JSON_VALID("settings") OR "settings" IS NULL)), "started_at" datetime NOT NULL, "finished_at" datetime NULL, "user_id" bigint NOT NULL REFERENCES "users_user" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model TrainingAttempt
--
CREATE TABLE "training_trainingattempt" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "order" integer unsigned NOT NULL CHECK ("order" >= 0), "prompt" text NOT NULL CHECK ((JSON_VALID("prompt") OR "prompt" IS NULL)), "expected_answer" varchar(40) NOT NULL, "user_answer" varchar(40) NOT NULL, "is_correct" bool NOT NULL, "response_ms" integer unsigned NOT NULL CHECK ("response_ms" >= 0), "created_at" datetime NOT NULL, "session_id" bigint NOT NULL REFERENCES "training_trainingsession" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create constraint training_session_mode_valid on model trainingsession
--
CREATE TABLE "new__training_trainingsession" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "mode" varchar(20) NOT NULL, "settings" text NOT NULL CHECK ((JSON_VALID("settings") OR "settings" IS NULL)), "started_at" datetime NOT NULL, "finished_at" datetime NULL, "user_id" bigint NOT NULL REFERENCES "users_user" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "training_session_mode_valid" CHECK ("mode" IN ('running_count', 'true_count', 'basic_strategy')));
INSERT INTO "new__training_trainingsession" ("id", "mode", "settings", "started_at", "finished_at", "user_id") SELECT "id", "mode", "settings", "started_at", "finished_at", "user_id" FROM "training_trainingsession";
DROP TABLE "training_trainingsession";
ALTER TABLE "new__training_trainingsession" RENAME TO "training_trainingsession";
CREATE INDEX "training_trainingattempt_created_at_8810d165" ON "training_trainingattempt" ("created_at");
CREATE INDEX "training_trainingattempt_session_id_d7771e35" ON "training_trainingattempt" ("session_id");
CREATE INDEX "training_trainingsession_started_at_6680040a" ON "training_trainingsession" ("started_at");
CREATE INDEX "training_trainingsession_user_id_b4a957ba" ON "training_trainingsession" ("user_id");
--
-- Create constraint training_attempt_session_order_unique on model trainingattempt
--
CREATE TABLE "new__training_trainingattempt" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "order" integer unsigned NOT NULL CHECK ("order" >= 0), "prompt" text NOT NULL CHECK ((JSON_VALID("prompt") OR "prompt" IS NULL)), "expected_answer" varchar(40) NOT NULL, "user_answer" varchar(40) NOT NULL, "is_correct" bool NOT NULL, "response_ms" integer unsigned NOT NULL CHECK ("response_ms" >= 0), "created_at" datetime NOT NULL, "session_id" bigint NOT NULL REFERENCES "training_trainingsession" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "training_attempt_session_order_unique" UNIQUE ("session_id", "order"));
INSERT INTO "new__training_trainingattempt" ("id", "order", "prompt", "expected_answer", "user_answer", "is_correct", "response_ms", "created_at", "session_id") SELECT "id", "order", "prompt", "expected_answer", "user_answer", "is_correct", "response_ms", "created_at", "session_id" FROM "training_trainingattempt";
DROP TABLE "training_trainingattempt";
ALTER TABLE "new__training_trainingattempt" RENAME TO "training_trainingattempt";
CREATE INDEX "training_trainingattempt_created_at_8810d165" ON "training_trainingattempt" ("created_at");
CREATE INDEX "training_trainingattempt_session_id_d7771e35" ON "training_trainingattempt" ("session_id");
--
-- Create constraint training_attempt_order_positive on model trainingattempt
--
CREATE TABLE "new__training_trainingattempt" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "order" integer unsigned NOT NULL CHECK ("order" >= 0), "prompt" text NOT NULL CHECK ((JSON_VALID("prompt") OR "prompt" IS NULL)), "expected_answer" varchar(40) NOT NULL, "user_answer" varchar(40) NOT NULL, "is_correct" bool NOT NULL, "response_ms" integer unsigned NOT NULL CHECK ("response_ms" >= 0), "created_at" datetime NOT NULL, "session_id" bigint NOT NULL REFERENCES "training_trainingsession" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "training_attempt_session_order_unique" UNIQUE ("session_id", "order"), CONSTRAINT "training_attempt_order_positive" CHECK ("order" >= 1));
INSERT INTO "new__training_trainingattempt" ("id", "order", "prompt", "expected_answer", "user_answer", "is_correct", "response_ms", "created_at", "session_id") SELECT "id", "order", "prompt", "expected_answer", "user_answer", "is_correct", "response_ms", "created_at", "session_id" FROM "training_trainingattempt";
DROP TABLE "training_trainingattempt";
ALTER TABLE "new__training_trainingattempt" RENAME TO "training_trainingattempt";
CREATE INDEX "training_trainingattempt_created_at_8810d165" ON "training_trainingattempt" ("created_at");
CREATE INDEX "training_trainingattempt_session_id_d7771e35" ON "training_trainingattempt" ("session_id");
COMMIT;

-- training.0002_surrender_modes
BEGIN;
--
-- Raw Python operation
--
-- THIS OPERATION CANNOT BE WRITTEN AS SQL
COMMIT;
