--liquibase formatted sql
--changeset dbykov:1

CREATE TABLE game_statistics (
    gameId BYTEA NOT NULL,
    frame INT NOT NULL,
    second DOUBLE PRECISION NOT NULL,
    playerId INT NOT NULL,

    m_currentLevel DOUBLE PRECISION NOT NULL,
    m_storage DOUBLE PRECISION NOT NULL,
    m_pull DOUBLE PRECISION NOT NULL,
    m_income DOUBLE PRECISION NOT NULL,
    m_expense DOUBLE PRECISION NOT NULL,
    m_share DOUBLE PRECISION NOT NULL,
    m_sent DOUBLE PRECISION NOT NULL,
    m_received DOUBLE PRECISION NOT NULL,
    m_excess DOUBLE PRECISION NOT NULL,

    e_currentLevel DOUBLE PRECISION NOT NULL,
    e_storage DOUBLE PRECISION NOT NULL,
    e_pull DOUBLE PRECISION NOT NULL,
    e_income DOUBLE PRECISION NOT NULL,
    e_expense DOUBLE PRECISION NOT NULL,
    e_share DOUBLE PRECISION NOT NULL,
    e_sent DOUBLE PRECISION NOT NULL,
    e_received DOUBLE PRECISION NOT NULL,
    e_excess DOUBLE PRECISION NOT NULL,

    CONSTRAINT pk_game_statistics PRIMARY KEY (gameId, frame, playerId),
    CONSTRAINT fk_games_id FOREIGN KEY (gameId) REFERENCES games(id),
    CONSTRAINT fk_game_players_id FOREIGN KEY (gameId, playerId) REFERENCES game_players(gameId, id)
);
