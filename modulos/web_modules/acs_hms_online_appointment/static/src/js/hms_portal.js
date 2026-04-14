odoo.define('acs_hms_online_appointment.acs_hms_online_appointment', function (require) {
    "use strict";
    
    require('web.dom_ready');

    $('.acs_appointment_slot').click(function() {
        var schedule_slot_input = $("input[name='schedule_slot_id']");
        var slot_date_input = $("input[name='slot_date']");
        
        var $slot_date = $(this).parent().parent();
        var $each_appointment_slot = $(this).parents().find('.acs_appointment_slot');
        var $each_slot_date = $(this).parents().find('.acs_slot_date');

        if ($(this).hasClass('acs_active') == true) {
            $each_slot_date.removeClass('acs_active');
            $each_appointment_slot.removeClass('acs_active');
            slot_date_input.val(slotdate_id);
            schedule_slot_input.val(slotline_id);
            
        } else {
            $each_slot_date.removeClass('acs_active');
            $each_appointment_slot.removeClass('acs_active');
            $(this).addClass('acs_active');
            $slot_date.addClass('acs_active');

            var slotdate_id = $slot_date.data('slotdate-id');
            var slotline_id = $(this).data('slotline-id')
            slot_date_input.val(slotdate_id);
            schedule_slot_input.val(slotline_id);
        }
    });

});