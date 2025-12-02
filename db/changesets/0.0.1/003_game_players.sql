--liquibase formatted sql
--changeset dbykov:1

CREATE TABLE game_players (
    gameId INT NOT NULL,
    id INT NOT NULL,
    name VARCHAR NOT NULL,
    chev INT NOT NULL,
    skill DOUBLE PRECISION,
    color INT NOT NULL,
    CONSTRAINT pk_game_players PRIMARY KEY (gameId, id),
    CONSTRAINT fk_games_id FOREIGN KEY (gameId) REFERENCES games(id)
);
