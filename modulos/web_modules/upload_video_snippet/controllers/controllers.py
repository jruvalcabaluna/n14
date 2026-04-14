# -*- coding: utf-8 -*-

import base64
import werkzeug
import logging
import json
_logger = logging.getLogger(__name__)

import odoo.http as http
from odoo.addons.http_routing.models.ir_http import slug
from odoo.http import request

class WebsiteVideosController(http.Controller):

    @http.route('/videos/upload/process', type="http", auth="user")
    def videos_upload_process(self, **kwargs):
        create_dict = {}
        create_dict['name'] = kwargs['name']
        create_dict['uploader_id'] = request.env.user.id
        for c_file in request.httprequest.files.getlist('file'):
            create_dict['data'] = base64.b64encode( c_file.read() )
        video = request.env['video.video'].create(create_dict)
        attachment = request.env['ir.attachment']
        attach_values = {
            'name': create_dict.get('name'),
            'type': 'binary',
            'datas': create_dict.get('data'),
            'res_model': 'video.video',
            'res_id': video.id,
            }
        attachment.sudo().create(attach_values)
        return json.dumps({
            'url': request.httprequest.host_url + 'videos/stream/' + str(video.id) + '.mp4',
            'msg': 'upload success'
        })

    @http.route('/videos/stream/<video>.mp4', type="http", auth="public")
    def videos_stream(self, video):
        """Video Stream"""
        video_media = request.env['video.video'].browse(int(video)).data
        headers = [
            ('Content-Type', 'video/mp4'),
        ]

        return werkzeug.wrappers.Response(base64.b64decode(video_media), headers=headers, direct_passthrough=True)