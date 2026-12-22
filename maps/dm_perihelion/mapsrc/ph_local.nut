// dm_perihelion without the server mod: the map itself respawns everyone 3 seconds after death, so it plays as a deathmatch in a plain
// local game. With the Perihelion plugin loaded this does nothing. generate.py puts the core spawn points into PH_POINTS.
PH_DELAY <- 3.0
PH_MONEY <- 16000
PH_CLOCK <- 3600                                                       // seconds shown on the round clock
PH_POINTS <- [/*POINTS*/]
PH_GUNS <- {weapon_ak47 = ["ammo_762mm", 3], weapon_m4a1 = ["ammo_556mm", 3], weapon_galil = ["ammo_556mm", 3], weapon_famas = ["ammo_556mm", 3], weapon_sg552 = ["ammo_556mm", 3], weapon_aug = ["ammo_762mm", 3],
    weapon_mp5navy = ["ammo_9mm", 4], weapon_p90 = ["ammo_57mm", 2], weapon_ump45 = ["ammo_45acp", 8], weapon_m3 = ["ammo_buckshot", 4], weapon_xm1014 = ["ammo_buckshot", 4], weapon_scout = ["ammo_762mm", 2],
    weapon_tmp = ["ammo_9mm", 4], weapon_mac10 = ["ammo_45acp", 8], weapon_awp = ["ammo_338mag", 3], weapon_g3sg1 = ["ammo_762mm", 3], weapon_sg550 = ["ammo_556mm", 3], weapon_m249 = ["ammo_556mm_box", 1]}
PH_RANDOM <- ["weapon_ak47", "weapon_m4a1", "weapon_galil", "weapon_famas", "weapon_sg552", "weapon_aug", "weapon_mp5navy", "weapon_p90", "weapon_ump45", "weapon_m3", "weapon_xm1014", "weapon_scout"]
PH_On <- false
PH_Died <- {}      // player index -> time of death
PH_Armed <- {}     // players who got their weapon for this life
PH_Kept <- {}      // player index -> main weapon to give back
PH_Loose <- {}     // dropped weapon -> when it was first seen lying around
PH_Taken <- {}     // spawn point -> when it was last used
PH_Clean <- 0.0
PH_Look <- 0.0
PH_Shop <- 0.0
PH_Cmd <- null

function PH_Rounds(ignore) { if (PH_Cmd != null && PH_Cmd.IsValid()) PH_Cmd.AcceptInput("Command", "mp_ignore_round_win_conditions " + ignore, null, null) }
function PH_Player(i) { local p = PlayerInstanceFromIndex(i); return p != null && p.IsValid() && p.GetTeam() > 1 ? p : null }
function PH_Weapon(p)                                                  // the main weapon a player carries, or null
{
    local w = null; while ((w = Entities.FindByClassname(w, "weapon_*")) != null) if (w.GetOwner() == p && w.GetClassname() in PH_GUNS) return w
    return null
}
// Far enough from every enemy, out of their sight, not on top of anyone, and still near the action.
function PH_Pick(team)
{
    local foes = [], all = [], now = Time(), list = []
    for (local i = 1; i <= MaxClients().tointeger(); i++) { local p = PH_Player(i); if (p != null && p.IsAlive()) { all.append(p.GetOrigin()); if (p.GetTeam() != team) foes.append(p.EyePosition()) } }
    foreach (n, s in PH_POINTS) {
        if (n in PH_Taken && now - PH_Taken[n] < 1.5) continue
        local pos = Vector(s[0], s[1], s[2]), near = 99999.0, busy = false
        foreach (q in all) if ((q - pos).Length() < 70.0) { busy = true; break }
        if (busy) continue
        foreach (q in foes) { local d = (q - pos).Length(); if (d < near) near = d }
        list.append({n = n, pos = pos, yaw = s[3], cost = (near < 650.0 ? (650.0 - near) * 4.0 : near < 99999.0 ? (near - 650.0) * 0.5 : 0.0) + RandomFloat(0.0, 120.0)})
    }
    if (list.len() == 0) return null
    list.sort(@(a, b) a.cost <=> b.cost)
    for (local k = 0; k < list.len() && k < 10; k++) {
        local seen = false; foreach (q in foes) if (TraceLine(q, list[k].pos + Vector(0, 0, 50), null) > 0.99) { seen = true; break }
        if (!seen) return list[k]
    }
    return list[0]
}
function PH_Arm(p, i)                                                  // people keep the gun they last carried, bots draw a new one
{
    local gun = !IsPlayerABot(p) && i in PH_Kept ? PH_Kept[i] : PH_RANDOM[RandomInt(0, PH_RANDOM.len() - 1)], t = {spawnflags = 1}
    t[gun] <- 1; t[PH_GUNS[gun][0]] <- PH_GUNS[gun][1]
    if (PH_Weapon(p) == null) { local e = SpawnEntityFromTable("game_player_equip", t); e.AcceptInput("Use", "", p, p); e.Destroy() }
    NetProps.SetPropInt(p, "m_iAccount", PH_MONEY); NetProps.SetPropInt(p, "m_ArmorValue", 100); NetProps.SetPropInt(p, "m_bHasHelmet", 1)
}
function PH_Respawn(p, i)
{
    local s = PH_Pick(p.GetTeam())
    NetProps.SetPropInt(p, "m_iPlayerState", 0); p.DispatchSpawn()
    if (!p.IsAlive()) return
    if (s != null) { PH_Taken[s.n] <- Time(); p.SetOrigin(s.pos); p.SnapEyeAngles(QAngle(0, s.yaw, 0)); p.SetVelocity(Vector(0, 0, 0)) }
}
// Buying normally stops 90 seconds into a round. Moving the start of the round forward keeps the shop open; shortening the round by the same
// amount keeps the clock running evenly.
function PH_KeepShopOpen(now)
{
    local g = Entities.FindByClassname(null, "cs_gamerules"); if (g == null) return
    local end = NetProps.GetPropFloat(g, "m_fRoundStartTime") + NetProps.GetPropInt(g, "m_iRoundTime")
    if (end - now < 300.0 || end - now > PH_CLOCK) end = now + PH_CLOCK
    NetProps.SetPropFloat(g, "m_fRoundStartTime", now); NetProps.SetPropInt(g, "m_iRoundTime", (end - now).tointeger())
}
function PH_Tidy()                                                     // rounds never end, so nothing else would clear dropped weapons
{
    local now = Time(), w = null, still = {}
    while ((w = Entities.FindByClassname(w, "weapon_*")) != null) if (w.GetOwner() == null) {
        local id = w.entindex(), since = id in PH_Loose ? PH_Loose[id] : now
        if (now - since > 12.0) w.Destroy(); else still[id] <- since
    }
    PH_Loose = still
}
function PH_Think()
{
    if (!PH_On) return 1.0
    local now = Time()
    for (local i = 1; i <= MaxClients().tointeger(); i++) {
        local p = PH_Player(i); if (p == null) { if (i in PH_Died) delete PH_Died[i]; if (i in PH_Armed) delete PH_Armed[i]; continue }
        if (p.IsAlive()) {
            if (i in PH_Died) { delete PH_Died[i]; if (i in PH_Armed) delete PH_Armed[i] }
            if (!(i in PH_Armed)) { PH_Arm(p, i); PH_Armed[i] <- true }
            else if (!IsPlayerABot(p) && now > PH_Look) { PH_Look = now + 0.3; local w = PH_Weapon(p); if (w != null) PH_Kept[i] <- w.GetClassname() }
            continue
        }
        local st = NetProps.GetPropInt(p, "m_iPlayerState"); if (st >= 1 && st <= 3) continue      // still choosing a team or a character
        if (!(i in PH_Died)) PH_Died[i] <- now
        else if (now - PH_Died[i] >= PH_DELAY - 0.008) PH_Respawn(p, i)
    }
    if (now > PH_Shop) { PH_Shop = now + 20.0; PH_KeepShopOpen(now) }
    if (now > PH_Clean) { PH_Clean = now + 2.0; PH_Tidy() }
    return 0.015
}
function OnPostSpawn()
{
    if (IsDedicatedServer()) return                                    // only for a game started from the menu; a server uses the mod
    if (Convars.GetFloat("ph_respawn") != null) return                 // the server mod does all of this, and more
    PH_On = true; PH_Cmd = SpawnEntityFromTable("point_servercommand", {targetname = "ph_local_cmd"}); PH_Rounds(1)
}
// the setting would outlive the map and stop rounds from ending elsewhere, so it goes back when the map closes
function OnGameEvent_player_disconnect(d)                              // the last thing a script hears when a local game closes
{
    local p = GetPlayerFromUserID(d.userid); if (PH_On && p != null && !IsPlayerABot(p) && p.entindex() == 1) { PH_On = false; PH_Rounds(0) }
}
function OnGameEvent_cs_win_panel_match(d) { if (PH_On) { PH_Rounds(0); PH_On = false } }
__CollectGameEventCallbacks(this)
