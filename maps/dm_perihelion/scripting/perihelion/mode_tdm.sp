/* Team Deathmatch: a kill on an enemy scores one point. */
ConVar cvTdmLimit, cvTdmLimitLarge;
void Tdm_Init()
{
    cvTdmLimit = CreateConVar("ph_tdm_limit", "75", "Kills to win Team Deathmatch in the small layout.", 0, true, 1.0);
    cvTdmLimitLarge = CreateConVar("ph_tdm_limit_large", "250", "Kills to win Team Deathmatch in the large layout.", 0, true, 1.0);
}
void Tdm_Kill(int victim, int killer) { if (killer > 0 && killer != victim && GetClientTeam(killer) != GetClientTeam(victim) && GetClientTeam(killer) > 1) Match_Score(GetClientTeam(killer), 1); }
