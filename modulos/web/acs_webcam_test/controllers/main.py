# -*- encoding: utf-8 -*-
import base64
from datetime import datetime
from odoo import http, _
from odoo.http import request
from odoo.exceptions import UserError

class AcsWebcam(http.Controller):

    @http.route(['/acs/webcam/<string:model>/<int:record_id>','/acs/webcam/<string:model>/<int:record_id>/<string:image_field>'], type='http', auth="user", website=True)
    def acs_webcam(self, model, record_id, image_field='', **kw):
        record = request.env[model].sudo().search([('id', '=', record_id)])
        values = { 'record': record.id, 
            'model': model, 
            'record_name': record.display_name,
            'image_field': image_field,
        }
        return request.render("acs_webcam_test.open_webcam", values)

    @http.route(['/acs/webcam/<string:model>/<int:record_id>/updateimage'], type="http", auth="public", methods=['post'], website=True)
    def acs_webcam_updateimage(self, model, record_id, **kwargs):
        record = request.env[model].sudo().browse([record_id])
        image_field = 'image_1920'
        if kwargs.get('image_field'):
            image_field = kwargs.get('image_field')
        record.write({image_field: kwargs.get('image_data')})
        att_o = request.env['ir.attachment']
        #print(bytes(kwargs.get('image_data').encode('UTF-8')))
        fdata = kwargs.get('image_data')#base64.b64encode(bytes(kwargs.get('image_data').encode('UTF-8')))
        att_o.sudo().create({
                    'name': record.name+' '+str(datetime.now())+'.jpeg',
                    'datas': kwargs.get('image_data'),
                    #'datas_fname': self.name+'.pdf',
                    'description': 'Lapida',
                    'res_model': 'mrp.production',
                    'res_id': record.id,
                    'type': 'binary',
                })
        #raise UserError(_('Aqui'))
        #return request.render("acs_webcam.close_webcam")

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
