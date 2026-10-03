from data_private import backup_admin_userids, cogm_userids, gm_userid, leader_userids_dict

def isAdmin(userid: str):
    return (int(userid) == gm_userid or
            int(userid) in cogm_userids or
            int(userid) in backup_admin_userids)

def isGymLeader(userid: str):
    return (int(userid) == gm_userid or
            int(userid) in cogm_userids or
            int(userid) in backup_admin_userids or
            int(userid) in list(leader_userids_dict.values()))
