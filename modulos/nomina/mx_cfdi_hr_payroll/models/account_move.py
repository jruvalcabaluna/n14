
from odoo import api, fields, models, tools, _
from lxml import etree
from odoo.exceptions import UserError
from zeep import Client
from zeep.transports import Transport

class AccountMove(models.Model):
    _inherit = 'account.move'

    @api.model
    def mx_cfdi_generate_cadena(self, xslt_path, cfdi_as_tree):
        '''Generate the cadena of the cfdi based on an xslt file.
        The cadena is the sequence of data formed with the information contained within the cfdi.
        This can be encoded with the certificate to create the digital seal.
        Since the cadena is generated with the invoice data, any change in it will be noticed resulting in a different
        cadena and so, ensure the invoice has not been modified.

        :param xslt_path: The path to the xslt file.
        :param cfdi_as_tree: The cfdi converted as a tree
        :return: A string computed with the invoice data called the cadena
        '''
        xslt_root = etree.parse(tools.file_open(xslt_path))
        return str(etree.XSLT(xslt_root)(cfdi_as_tree))

# class AccountEdiFormat(models.Model):
#     _inherit = 'account.edi.format'

#     def _mx_cfdi_solfact_sign(self, move, credentials, cfdi):
        
#         try:
#             transport = Transport(timeout=20)
#             print("************** Transport **************")
#             print(transport)
#             client = Client(credentials['url'], transport=transport)
#             print("************** Client **************")
#             print(client)
#             print("************** Credentials **************")
#             print(credentials)
#             print(credentials['username'])
#             print(credentials['password'])
#             print("********** CFDI **************")
#             print(cfdi)
#             response = client.service.timbrar(credentials['username'], credentials['password'], cfdi, False)
#             print("************ Response %s **************")%(str(response))
#         except Exception as e:
#             return {
#                 'errors': [_("The Solucion Factible service failed to sign with the following error: %s", str(e))],
#             }

#         res = response.resultados

#         cfdi_signed = getattr(res[0] if res else response, 'cfdiTimbrado', None)
#         raise UserError(_(cfdi_signed))
#         if cfdi_signed:
#             return {
#                 'cfdi_signed': cfdi_signed,
#                 'cfdi_encoding': 'str',
#             }

#         msg = getattr(res[0] if res else response, 'mensaje', None)
#         code = getattr(res[0] if res else response, 'status', None)
#         errors = []
#         if code:
#             errors.append(_("Code : %s") % code)
#         if msg:
#             errors.append(_("Message : %s") % msg)
#         return {'errors': errors}
