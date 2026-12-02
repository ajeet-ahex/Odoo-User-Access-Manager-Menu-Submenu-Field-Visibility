from odoo import api, fields, models
from odoo.exceptions import ValidationError
from lxml import etree


class UserAppVisibilityFieldRule(models.Model):
    _name = 'user.app.visibility.field.rule'
    _description = 'Per-user Hidden Field Rule'
    _order = 'model_id, id'

    user_id = fields.Many2one(
        comodel_name='res.users',
        required=True,
        ondelete='cascade',
        index=True,
    )
    model_id = fields.Many2one(
        comodel_name='ir.model',
        string='Model',
        required=True,
        ondelete='cascade',
        index=True,
    )
    field_ids = fields.Many2many(
        comodel_name='ir.model.fields',
        relation='user_app_visibility_hidden_field_rel',
        column1='rule_id',
        column2='field_id',
        string='Fields to Hide',
        domain="[('model_id', '=', model_id)]",
        help='These fields are removed from this user’s form, list, and search views.',
    )

    _sql_constraints = [
        ('user_model_unique', 'unique(user_id, model_id)',
         'Create only one hidden-field rule per user and model.'),
    ]

    @api.constrains('model_id', 'field_ids')
    def _check_fields_match_model(self):
        for rule in self:
            if rule.field_ids.filtered(lambda field: field.model_id != rule.model_id):
                raise ValidationError('All selected fields must belong to the selected model.')

    @api.model_create_multi
    def create(self, vals_list):
        rules = super().create(vals_list)
        self.env.registry.clear_cache()
        return rules

    def write(self, vals):
        result = super().write(vals)
        self.env.registry.clear_cache()
        return result

    def unlink(self):
        result = super().unlink()
        self.env.registry.clear_cache()
        return result


class BaseModel(models.AbstractModel):
    _inherit = 'base'

    @api.model
    def get_view(self, view_id=None, view_type='form', **options):
        result = super().get_view(view_id=view_id, view_type=view_type, **options)
        user = self.env.user
        if not result.get('arch'):
            return result

        rules = self.env['user.app.visibility.field.rule'].sudo().search([
            ('user_id', '=', user.id),
        ])
        hidden_fields_by_model = {
            rule.model_id.model: set(rule.field_ids.mapped('name'))
            for rule in rules if rule.field_ids
        }
        if not hidden_fields_by_model:
            return result

        root = etree.fromstring(result['arch'].encode())

        def filter_model_nodes(container, model_name):
            hidden_names = hidden_fields_by_model.get(model_name, set())
            model_fields = self.env[model_name]._fields
            for node in list(container):
                if node.tag == 'label' and node.get('for') in hidden_names:
                    node.set('invisible', 'True')
                    continue
                if node.tag == 'field':
                    field_name = node.get('name')
                    if field_name in hidden_names:
                        # Keep the field in the view so other modifiers can still
                        # evaluate expressions that depend on its value.
                        node.set('invisible', 'True')
                        if node.getparent() is not None and node.getparent().tag == 'list':
                            node.set('column_invisible', 'True')
                        continue
                    field = model_fields.get(field_name)
                    if field and field.type in ('one2many', 'many2many'):
                        for subview in list(node):
                            filter_model_nodes(subview, field.comodel_name)
                        continue
                filter_model_nodes(node, model_name)

        filter_model_nodes(root, self._name)
        result['arch'] = etree.tostring(root, encoding='unicode')
        return result
