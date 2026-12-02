from odoo import models, fields, api
from odoo.exceptions import AccessError


class ResUsers(models.Model):
    """
    Inherits the Odoo User model (res.users) to add custom fields and logic
    for restricting application visibility on the home dashboard.
    """
    _inherit = 'res.users'

    # 1. FUNCTIONAL FIELD: Restrict Applications Toggle
    # When active, the applications in the many-to-many list below are hidden.
    # If unchecked, standard Odoo access rights will apply.
    restrict_applications = fields.Boolean(
        string='Restrict Applications',
        default=False,
        help='When enabled, the selected applications will be hidden '
             'from this user on the home dashboard.',
    )

    # 2. FUNCTIONAL FIELD: Hidden Applications List
    # A list of root-level applications to hide.
    # The domain is set to '[("parent_id", "=", False)]' so administrators can only select
    # main applications (root menus) and not individual submenus or actions.
    hidden_app_ids = fields.Many2many(
        comodel_name='ir.ui.menu',
        relation='res_users_visible_app_rel',
        column1='user_id',
        column2='menu_id',
        string='Applications to Hide',
        domain=[('parent_id', '=', False)],
        help='Select the root application menus to hide from this user '
             'when restriction is enabled.',
    )

    hidden_submenu_ids = fields.Many2many(
        comodel_name='ir.ui.menu',
        relation='res_users_hidden_submenu_rel',
        column1='user_id',
        column2='menu_id',
        string='Submenus to Hide',
        domain=[('parent_id', '!=', False)],
        help='Select individual menus to hide. Descendants of a selected menu '
             'are hidden as well.',
    )

    hidden_field_rule_ids = fields.One2many(
        comodel_name='user.app.visibility.field.rule',
        inverse_name='user_id',
        string='Hidden Fields',
        help='Choose fields to hide from this user in form, list, and search views.',
    )

    @api.model
    def get_user_app_visibility_info(self):
        """
        TECHNICAL HELPER API:
        Called by Odoo's frontend JavaScript framework during session initialization.
        Returns a dictionary indicating whether restrictions are active and a list of
        menu IDs to hide.
        
        Example Output:
            {
                'restrict': True,
                'hidden_menu_ids': [42, 108]
            }
        """
        user = self.env.user
        if user.restrict_applications:
            return {
                'restrict': True,
                'hidden_menu_ids': user.hidden_app_ids.ids,
            }
        return {
            'restrict': False,
            'hidden_menu_ids': [],
        }

    def write(self, vals):
        """
        SECURITY & CACHE CONTROL:
        Overrides the standard write method to perform two critical tasks:
        1. Security Check: Prevent non-admin users from changing their own app restrictions.
        2. Cache Clearing: Force-clears Odoo's menu caches immediately when changes are saved
           so the restriction applies in real-time without requiring a server restart.
        """
        # Define fields related to application restriction
        restricted_fields = {
            'restrict_applications', 'hidden_app_ids', 'hidden_submenu_ids',
            'hidden_field_rule_ids',
        }
        
        # If any of the restriction settings are being modified
        if restricted_fields.intersection(vals.keys()):
            # Allow modification only if the current user is an administrator or belongs to the System group
            if not self.env.user._is_admin() and \
               not self.env.user.has_group('base.group_system'):
                raise AccessError(
                    self.env._('Only administrators can modify application visibility settings.')
                )
        
        # Execute standard save operation
        res = super().write(vals)
        
        # If settings were successfully updated, clear Odoo's registry caches
        # so that Odoo's menu service recalculates the visible menus for the user.
        if restricted_fields.intersection(vals.keys()):
            self.env.registry.clear_cache()
            
        return res
