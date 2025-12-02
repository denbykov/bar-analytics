--liquibase formatted sql
--changeset dbykov:1

CREATE TABLE game_players (
    gameId BYTEA NOT NULL,
    id INT NOT NULL,
    playerId INT NOT NULL,
    name VARCHAR NOT NULL,
    chev INT NOT NULL,
    skill DOUBLE PRECISION,
    color INT NOT NULL CHECK (color >= 0 AND color <= 16777215),
    CONSTRAINT pk_game_players PRIMARY KEY (gameId, id),
    CONSTRAINT fk_games_id FOREIGN KEY (gameId) REFERENCES games(id)
);
