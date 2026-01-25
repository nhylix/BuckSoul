from addons.rr_atlas import get_collection
database = get_collection("servers")


def server_check(guild):
    server_doc = database.find_one({"_id": guild.id})

    if not server_doc:
        # Create default structure
        server_doc = {
            "_id": guild.id,
            "_name": guild.name,
            "roles": {
                "malevolent": [],
                "benevolent": [],
                "purple": [],
                "crazy": [],
                "tien": [],
                "dead": [],
                "manager": []
            }
        }
        database.insert_one(server_doc)
    else:
        # Update name if it changed
        if server_doc.get("_name") != guild.name:
            database.update_one(
                {"_id": guild.id},
                {"$set": {"_name": guild.name}}
            )
            server_doc["_name"] = guild.name  # Update local copy too

    return server_doc


def add_role(guild_id, role_name, user_id):
    """Add user to a role in the database"""
    database.update_one(
        {"_id": guild_id},
        # $addToSet prevents duplicates
        {"$addToSet": {f"roles.{role_name}": user_id}}
    )


def remove_role(guild_id, role_name, user_id):
    """Remove user from a role"""
    database.update_one(
        {"_id": guild_id},
        {"$pull": {f"roles.{role_name}": user_id}}
    )


def get_user_roles(guild_id, user_id):
    """Returns list of role names the user has"""
    server_doc = database.find_one({"_id": guild_id})
    if not server_doc:
        return []

    user_roles = []
    for role_name, user_list in server_doc["roles"].items():
        if user_id in user_list:
            user_roles.append(role_name)

    return user_roles


def check_for_role(guild_id, user_id, role_name):
    """Check if user has a specific role"""
    return role_name in get_user_roles(guild_id, user_id)


def get_role_members(guild_id, role_name):
    """Get list of user IDs in a role"""
    server_doc = database.find_one({"_id": guild_id})
    if not server_doc:
        return []

    return server_doc["roles"].get(role_name, [])


def clear_role(guild_id, role_name):
    """Remove all users from a role (useful for reset command)"""
    database.update_one(
        {"_id": guild_id},
        {"$set": {f"roles.{role_name}": []}}
    )


def get_available_roles():
    """Returns list of valid role names"""
    return ["malevolent", "benevolent", "purple", "crazy", "tien", "dead", "manager"]
