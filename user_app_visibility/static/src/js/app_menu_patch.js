/** @odoo-module **/

// Import standard components and utilities from Odoo's frontend framework
import { patch } from "@web/core/utils/patch";
import { useService } from "@web/core/utils/hooks";
import { HomeMenu } from "@web_enterprise/webclient/home_menu/home_menu";
import { registry } from "@web/core/registry";
import { reactive } from "@odoo/owl";

// ─────────────────────────────────────────────────────────────────────────────
//  Service: user_app_visibility
//  
//  FUNCTIONAL EXPLANATION:
//  This service runs automatically when the user logs in. It requests the user's
//  custom restriction configuration from the Odoo server and caches it.
//  It then provides a helper method "isAppVisible" that other components can
//  call to verify if a specific application icon should be displayed.
// ─────────────────────────────────────────────────────────────────────────────
const userAppVisibilityService = {
    name: "user_app_visibility",
    dependencies: ["orm"], // Requires Odoo's Object Relational Mapping (ORM) service to call the server

    async start(env, { orm }) {
        // Default values: by default, we do not restrict any application
        let visibilityInfo = { restrict: false, hidden_menu_ids: [] };

        try {
            // Trigger a quick database query call to res.users to fetch user visibility settings
            visibilityInfo = await orm.call(
                "res.users",
                "get_user_app_visibility_info",
                [],
                {}
            );
        } catch (error) {
            console.warn("[UserAppVisibility] Could not fetch visibility info from server:", error);
        }

        // OWL Reactivity: Wraps the state in a "reactive" wrapper.
        // If the state changes, the UI components automatically reload/redraw.
        const state = reactive({
            restrict: visibilityInfo.restrict,
            hiddenMenuIds: new Set(visibilityInfo.hidden_menu_ids),
        });

        return {
            /**
             * returns true if the application icon is allowed to be rendered, false otherwise.
             * @param {Object} menuItem – a menu database record representation
             * @returns {boolean}
             */
            isAppVisible(menuItem) {
                if (!state.restrict) {
                    return true; // No restrictions are active, show everything
                }
                // menuItem.id corresponds to the database ID of the ir.ui.menu record
                return !state.hiddenMenuIds.has(menuItem.id);
            },

            // Getter helper indicating if restriction is active
            get restrict() {
                return state.restrict;
            },
        };
    },
};

// Register the custom visibility service into Odoo's main services registry
registry.category("services").add("user_app_visibility", userAppVisibilityService);


// ─────────────────────────────────────────────────────────────────────────────
//  Patch: HomeMenu (App Switcher Dashboard)
//  
//  FUNCTIONAL EXPLANATION:
//  Odoo Enterprise renders the grid of application icons on the home screen
//  using the "HomeMenu" component. This patch hooks into that component's
//  methods to filter the list of visible applications *before* it is drawn on 
//  the screen.
// ─────────────────────────────────────────────────────────────────────────────
patch(HomeMenu.prototype, {
    setup() {
        // Run standard setup code
        super.setup(...arguments);
        // Connect to the user_app_visibility service we defined above
        this.userAppVisibility = useService("user_app_visibility");
    },

    /**
     * Override the displayedApps getter (the list used by the XML template).
     * Filters out applications selected for hiding.
     */
    get displayedApps() {
        // Fetch the original list of apps that the user has permission to see by group rights
        const allApps = super.displayedApps;
        
        // If restrictions are not enabled, display all apps normally
        if (!this.userAppVisibility.restrict) {
            return allApps;
        }
        
        // Filter out selected applications; keep all other apps.
        return allApps.filter((app) => this.userAppVisibility.isAppVisible(app));
    },
});
