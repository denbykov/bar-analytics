--liquibase formatted sql
--changeset dbykov:1

CREATE TABLE game_teams (
    gameId BYTEA NOT NULL,
    id INT NOT NULL,
    playerId INT NOT NULL,
    CONSTRAINT pk_game_teams PRIMARY KEY (gameId, id, playerId),
    CONSTRAINT fk_games_id FOREIGN KEY (gameId) REFERENCES games(id),
    CONSTRAINT fk_game_players_id FOREIGN KEY (gameId, playerId) REFERENCES game_players(gameId, id)
);
