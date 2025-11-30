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

local kill_engine_on_exit = false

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

local function establishTCPSession()
    sock = socket.tcp()
    if not sock then
        log_error("Failed to create TCP socket")
        return false
    end

    sock:settimeout(5)

    local host = replay_info.replay_info_host
    local port = replay_info.replay_info_port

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

    kill_engine_on_exit = true

    if not isSpectator() then
        panic("Not in a spectator mode")
        return
    end

    if not loadReplayInfo() then
        die()
        return
    end
    
    listAccessibleFunctions()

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

    if kill_engine_on_exit then
        Spring.Quit()
    end
end
