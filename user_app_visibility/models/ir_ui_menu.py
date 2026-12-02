from odoo import models, api

class IrUiMenu(models.Model):
    """
    Inherits the Odoo Menu model (ir.ui.menu) to control menu visibility on the backend.
    """
    _inherit = 'ir.ui.menu'

    def _filter_visible_menus(self):
        """
        BACKEND MENU FILTERING:
        Overrides Odoo's native menu filtering method. Odoo calls this method to determine 
        which menus (including apps, side menus, and submenus) are visible to the logged-in user.
        
        How it works:
        1. Fetch the default list of visible menus (based on standard user security groups/access rights).
        2. Check if the current user has "Restrict Applications" turned ON.
        3. If restrictions are enabled, extract the hidden application (root menu) IDs.
        4. For each menu, determine its root parent using the `parent_path` field (e.g. '1/4/12/' -> root is 1).
        5. Remove menus that belong to the selected root applications.
        """
        # Call the original method to get menus allowed by standard access rights
        res = super()._filter_visible_menus()
        
        user = self.env.user
        
        # If application restriction is enabled for the user
        if user.restrict_applications:
            # Gather the database IDs of the selected applications to hide
            hidden_app_ids = set(user.hidden_app_ids.ids)
            hidden_submenu_ids = set(user.hidden_submenu_ids.ids)
            
            # Helper function to check if a specific menu item is allowed
            def is_allowed(menu):
                path_ids = {
                    int(menu_id) for menu_id in (menu.parent_path or '').split('/')
                    if menu_id
                }
                if menu.id in hidden_submenu_ids or path_ids.intersection(hidden_submenu_ids):
                    return False

                # Odoo's `parent_path` is a string storing the tree path from the root, e.g., '10/14/19/'
                # The first number (split by '/') represents the top-level application ID.
                if not menu.parent_path:
                    # Fallback method in case the parent path is empty or not computed
                    root = menu
                    while root.parent_id:
                        root = root.parent_id
                    return root.id not in hidden_app_ids
                
                # Extract the top-level (root) application ID from the parent path
                root_id = int(menu.parent_path.split('/')[0])
                
                # Keep the menu unless its root application is selected for hiding
                return root_id not in hidden_app_ids

            # Filter out menus belonging to the selected root applications
            res = res.filtered(is_allowed)
            
        return res
