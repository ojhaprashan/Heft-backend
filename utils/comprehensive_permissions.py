"""
Comprehensive Permissions Seed Data
Creates all permissions for every resource in the system
"""

COMPREHENSIVE_PERMISSIONS = [
    # Dashboard permissions
    {
        "name": "view_dashboard",
        "resource": "dashboard",
        "action": "read",
        "description": "View dashboard overview"
    },
    
    # Customers permissions
    {
        "name": "view_customers",
        "resource": "customers",
        "action": "read",
        "description": "View customer list"
    },
    {
        "name": "create_customer",
        "resource": "customers",
        "action": "create",
        "description": "Create new customers"
    },
    {
        "name": "update_customer",
        "resource": "customers",
        "action": "update",
        "description": "Update customer information"
    },
    {
        "name": "delete_customer",
        "resource": "customers",
        "action": "delete",
        "description": "Delete customers"
    },
    {
        "name": "export_customers",
        "resource": "customers",
        "action": "export",
        "description": "Export customer data"
    },
    {
        "name": "import_customers",
        "resource": "customers",
        "action": "import",
        "description": "Import customer data"
    },
    
    # Quotations permissions
    {
        "name": "view_quotations",
        "resource": "quotations",
        "action": "read",
        "description": "View quotations"
    },
    {
        "name": "create_quotation",
        "resource": "quotations",
        "action": "create",
        "description": "Create quotations"
    },
    {
        "name": "update_quotation",
        "resource": "quotations",
        "action": "update",
        "description": "Update quotations"
    },
    {
        "name": "delete_quotation",
        "resource": "quotations",
        "action": "delete",
        "description": "Delete quotations"
    },
    {
        "name": "export_quotation",
        "resource": "quotations",
        "action": "export",
        "description": "Export quotations and generate PDF"
    },
    {
        "name": "import_quotation",
        "resource": "quotations",
        "action": "import",
        "description": "Import quotation data"
    },
    
    # Inventory permissions
    {
        "name": "view_inventory",
        "resource": "inventory",
        "action": "read",
        "description": "View inventory items"
    },
    {
        "name": "create_inventory",
        "resource": "inventory",
        "action": "create",
        "description": "Create inventory items"
    },
    {
        "name": "update_inventory",
        "resource": "inventory",
        "action": "update",
        "description": "Update inventory items"
    },
    {
        "name": "delete_inventory",
        "resource": "inventory",
        "action": "delete",
        "description": "Delete inventory items"
    },
    {
        "name": "export_inventory",
        "resource": "inventory",
        "action": "export",
        "description": "Export inventory data"
    },
    {
        "name": "import_inventory",
        "resource": "inventory",
        "action": "import",
        "description": "Import inventory items from Zoho"
    },
    
    # Users management permissions
    {
        "name": "view_users",
        "resource": "users",
        "action": "read",
        "description": "View user list"
    },
    {
        "name": "create_user",
        "resource": "users",
        "action": "create",
        "description": "Create new users"
    },
    {
        "name": "update_user",
        "resource": "users",
        "action": "update",
        "description": "Update user information"
    },
    {
        "name": "delete_user",
        "resource": "users",
        "action": "delete",
        "description": "Delete users"
    },
    {
        "name": "assign_roles",
        "resource": "users",
        "action": "assign_role",
        "description": "Assign roles to users"
    },
    {
        "name": "manage_users",
        "resource": "users",
        "action": "manage",
        "description": "Full user management"
    },
    
    # Roles management permissions
    {
        "name": "view_roles",
        "resource": "roles",
        "action": "read",
        "description": "View roles"
    },
    {
        "name": "manage_roles",
        "resource": "roles",
        "action": "manage",
        "description": "Create, update, delete roles"
    },
    
    # Permissions management (read-only in UI)
    {
        "name": "view_permissions",
        "resource": "permissions",
        "action": "read",
        "description": "View system permissions"
    },
    {
        "name": "manage_permissions",
        "resource": "permissions",
        "action": "manage",
        "description": "Manage system permissions"
    },
    
    # Zoho Import permissions
    {
        "name": "import_from_zoho",
        "resource": "zoho_import",
        "action": "read",
        "description": "Import data from Zoho"
    },
    {
        "name": "manage_zoho_import",
        "resource": "zoho_import",
        "action": "manage",
        "description": "Manage Zoho import settings"
    },
    
    # Backup permissions
    {
        "name": "view_backups",
        "resource": "backup",
        "action": "read",
        "description": "View backup status and information"
    },
    {
        "name": "manage_backups",
        "resource": "backup",
        "action": "manage",
        "description": "Create, download, and manage database backups"
    },
]


def get_all_permissions():
    """Return all comprehensive permissions"""
    return COMPREHENSIVE_PERMISSIONS
