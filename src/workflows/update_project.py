"""
Update Project Workflow
Updates specific components of a project.
"""
import os
import json


def update_project_component(project_path, component, **kwargs):
    """
    Update a project component metadata.
    
    Args:
        project_path: Path to project
        component: 'script', 'audio', 'images', 'video'
        kwargs: Values to update
    """
    try:
        config_path = os.path.join(project_path, "config.json")
        if not os.path.exists(config_path):
            print(f"Config not found at {config_path}")
            return {"success": False, "error": "Config not found"}
            
        with open(config_path, 'r') as f:
            config = json.load(f)
            
        if "updates" not in config:
            config["updates"] = []
            
        update_record = {
            "component": component,
            "timestamp": kwargs.get("timestamp"),
            "changes": kwargs
        }
        config["updates"].append(update_record)
        
        # Logic to mark dependencies as outdated?
        # For now just logging the update.
        
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)
            
        print(f"Updated project config for {component}")
        return {"success": True, "config": config}

    except Exception as e:
        print(f"Error updating project: {e}")
        return {"success": False, "error": str(e)}
