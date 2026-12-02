{
    'name': 'Odoo User Access Manager – Menu, Submenu & Field Visibility',
    'version': '19.0.1.0.0',
    'summary': 'Control application, menu, and field visibility per user',
    'description': """
        Allows administrators to control application and submenu visibility,
        and hide selected fields in views for each individual user.
    """,
    'category': 'Administration',
    'author': 'Ahex Technologies',
    'images': ['static/description/banner.gif'],
    'depends': ['base', 'web', 'web_enterprise'],
    'data': [
        'security/ir.model.access.csv',
        'views/res_users_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'user_app_visibility/static/src/js/app_menu_patch.js',
            'user_app_visibility/static/src/xml/app_menu_patch.xml',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'OPL-1',
}
