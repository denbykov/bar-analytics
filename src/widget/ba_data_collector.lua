function widget:GetInfo()
	return {
		name         = "BA Data Collector",
		desc         = "Collects data, and sends them over the TCP to the BA Aggregator",
		author       = "denbykov",
		date         = "2025-11-30",
		layer        = 0,
		enabled      = true
	}
end

local replay_info = {}
local sock

local killEngineOnExit = false

local playerIds = {}

local function log(s)
    Spring.Echo("BA Data Collector: " .. s)
end

local function log_error(s)
    log("Error: " .. s)
end

local function panic(s)
    log("Critical: " .. s)
    widgetHandler:RemoveWidget()
end

local function die()
    widgetHandler:RemoveWidget()
end

local function listAccessibleFunctions()
    local max_depth = 4
    local visited = {}
    local function_list = {}
    local counter = 0

    -- Get environment using Spring's method
    local env = _G or getfenv(2)  -- Try different environment access methods
    
    -- Fallback: Use debug library if available
    if not env and debug and debug.getupvalue then
        local i = 1
        while true do
            local name, value = debug.getupvalue(2, i)
            if not name then break end
            if name == "_ENV" or name == "_G" then
                env = value
                break
            end
            i = i + 1
        end
    end

    -- Final fallback: Use widget table
    env = env or widget or {}

    -- Recursive traversal function
    local function traverse(t, path, depth)
        if depth > max_depth or type(t) ~= "table" or visited[t] then return end
        
        -- Track visited tables
        counter = counter + 1
        visited[t] = counter
        
        for key, value in pairs(t) do
            if type(key) == "string" then
                local new_path = path and (path .. "." .. key) or key
                
                if type(value) == "function" then
                    table.insert(function_list, new_path)
                elseif type(value) == "table" and not visited[value] then
                    traverse(value, new_path, depth + 1)
                end
            end
        end
    end

    traverse(env, nil, 0)
    table.sort(function_list)

    log("Accessible functions:")
    for _, func_name in ipairs(function_list) do
        log(func_name)
    end
end

local function isSpectator()
	local _, _, spectator = Spring.GetPlayerInfo(Spring.GetMyPlayerID(), false)
	return spectator
end

local function loadReplayInfo()
    log("Loading replay info")

    local success, err = pcall(function()
        VFS.Include("replay_info.lua", replay_info) -- load the replay info
    end)
    
    if not success then
        log_error("Error loading replay info: " .. (err or "unknown error"))
        return false
    end

    -- validate!

    return true
end

local function sendMessage(message)
    if not sock then
        panic("Socket is nil")
        return false
    end

    local bytes_sent, send_err = sock:send(message)
    if not bytes_sent then
        log_error("Send failed: " .. (send_err or "unknown error"))
        return false
    end

    return true
end

local function establishTCPSession()
    sock = socket.tcp()
    if not sock then
        log_error("Failed to create TCP socket")
        return false
    end

    sock:settimeout(5)

    local host = replay_info.aggregator_host
    local port = replay_info.aggregator_port

    local success, err = sock:connect(host, port)

    if not success then
        log_error("Connection failed: " .. (err or "unknown error"))
        return false
    end

    return true
end

local function setMaxReplaySpeed()
    Spring.SendCommands("setmaxspeed 9999")
    Spring.SendCommands("setminspeed 9999")
end

function widget:Initialize()
    log("Initializing")

    if (Spring.GetConfigInt('Headless', 0) == 0) then
        panic("Not in a headless mode")
        return
    end

    killEngineOnExit = true

    if not isSpectator() then
        panic("Not in a spectator mode")
        return
    end

    if not loadReplayInfo() then
        die()
        return
    end
    
    -- listAccessibleFunctions()

    if not establishTCPSession() then
        die()
        return
    end

    setMaxReplaySpeed()

    log("Initializing completed")
end

function widget:Shutdown()
    log("Shutting down")

    if sock then
        sock:close()
    end

    if killEngineOnExit then
        Spring.Quit()
    end
end

function widget:GameStart()
    log("Game start...")

    local header = { "players" }
    local playerColors = {}

    for playerId = 0, 255 do
        local playerName, active, spectator, teamID, allyTeamID = Spring.GetPlayerInfo(playerId)

        if playerName and not spectator then
            local r, g, b = Spring.GetTeamColor(teamID)
            table.insert(playerIds, playerId)
            table.insert(playerColors, playerId .. ',' .. r .. ",".. g .. "," .. b)
        end
    end

    local message = table.concat(header, ",")
                      .. "," .. table.concat(playerColors, ",")
                      .. "\n"
    if not sendMessage(message) then
        die()
    end
end

function widget:GameFrame(frame)  
    local frameNum = frame
    local stats_rate = replay_info.stats_rate

    local time = Spring.GetGameSeconds()
    local time_int = math.floor(time + 0.5)
    
    if (frameNum % stats_rate == 0) then
        for _, playerId in ipairs(playerIds) do
            local playerName, active, spectator, teamID, allyTeamID = Spring.GetPlayerInfo(playerId)

            -- GetTeamResources definition https://github.com/beyond-all-reason/RecoilEngine/blob/49e2613a8d11ab4061629b1ccc4ccba0cd5fd942/rts/Lua/LuaSyncedRead.cpp#L1817-L1873
            local metal  = { Spring.GetTeamResources(teamID, "m") }
            local energy = { Spring.GetTeamResources(teamID, "e") }
            
            -- activeUnits = Spring.GetTeamUnitCount(teamID)
            -- unitsKilled, unitsDied, unitsCapturedBy, unitsCapturedFrom, unitsReceived, unitsSent = Spring.GetTeamUnitStats(teamID)
            -- damageDealt, damageReceived = Spring.GetTeamDamageStats(teamID)
            -- maxUnits, currentUnits = Spring.GetTeamMaxUnits(teamID)

            local header = { "frame", frameNum, time_int, playerId }
            local message = table.concat(header, ",")
                          .. "," .. table.concat(metal, ",")
                          .. "," .. table.concat(energy, ",")
                          .. "\n"

            if not sendMessage(message) then
                die()
            end
        end
    end
end
