#pragma once
#include "rednose/helpers/ekf.h"
extern "C" {
void car_update_25(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea);
void car_update_24(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea);
void car_update_30(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea);
void car_update_26(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea);
void car_update_27(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea);
void car_update_29(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea);
void car_update_28(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea);
void car_update_31(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea);
void car_err_fun(double *nom_x, double *delta_x, double *out_1726185782615337011);
void car_inv_err_fun(double *nom_x, double *true_x, double *out_8350365675128862154);
void car_H_mod_fun(double *state, double *out_7912876290358696477);
void car_f_fun(double *state, double dt, double *out_5507038365404902671);
void car_F_fun(double *state, double dt, double *out_3006385484995782825);
void car_h_25(double *state, double *unused, double *out_1367166560870594075);
void car_H_25(double *state, double *unused, double *out_7548710492815254362);
void car_h_24(double *state, double *unused, double *out_5722580156794344219);
void car_H_24(double *state, double *unused, double *out_3479641947217370361);
void car_h_30(double *state, double *unused, double *out_1642360623155099964);
void car_H_30(double *state, double *unused, double *out_8379700622387048627);
void car_h_26(double *state, double *unused, double *out_3359312644505745681);
void car_H_26(double *state, double *unused, double *out_3807207173941198138);
void car_h_27(double *state, double *unused, double *out_323281273865086885);
void car_H_27(double *state, double *unused, double *out_846250850887221253);
void car_h_29(double *state, double *unused, double *out_1170191480114753419);
void car_H_29(double *state, double *unused, double *out_3531245507002038348);
void car_h_28(double *state, double *unused, double *out_5975384809444917506);
void car_H_28(double *state, double *unused, double *out_5494875778567364599);
void car_h_31(double *state, double *unused, double *out_9186638017954434182);
void car_H_31(double *state, double *unused, double *out_3180999071707846662);
void car_predict(double *in_x, double *in_P, double *in_Q, double dt);
void car_set_rotational_inertia(double x);
void car_set_center_to_front(double x);
void car_set_center_to_rear(double x);
void car_set_stiffness_front(double x);
void car_set_stiffness_rear(double x);
}