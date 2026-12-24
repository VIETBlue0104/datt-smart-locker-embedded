#ifndef GUI_H
#define GUI_H

#include <stdbool.h>
#include "lvgl.h"

#ifdef __cplusplus
extern "C" {
#endif

void gui_init(void);
void gui_set_locker_maintenance(bool enabled);
void gui_show_compartment_selection(const bool available[2], const bool reserved[2],
                                    const bool occupied[2]);
void gui_show_order_invalid(void);  // Gọi khi Server gửi verified/order = -1
int locker_select_and_open_compartment(int index);
void gui_open_send_screen(void);    // Gọi khi Server gửi 1
void locker_begin_shipper_verification(bool reclaim);
void locker_cancel_shipper_session(void);
void gui_show_reclaim_waiting(void);
void gui_show_shipper_next_action(bool reclaim);
void gui_show_verify_failed(void);  // Gọi khi Server gửi 0
void nhap_OTP_nhan(void) ;
void nhan_show_verify_failed(void) ;
void nhap_show_methods(void);
void nhap_show_no_order(void);
void nhap_show_has_order(char *str) ;
void gui_show_home_screen(void) ;
void show_lock_open(char *str) ;
void gui_show_warning_screen(char *str);
void gui_show_exception(char *str) ;
void gui_show_wrong_otp(void);
#ifdef __cplusplus
}
#endif

#endif // GUI_H