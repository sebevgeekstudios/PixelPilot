#pragma once
#include "rednose/helpers/ekf.h"
extern "C" {
void pose_update_4(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea);
void pose_update_10(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea);
void pose_update_13(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea);
void pose_update_14(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea);
void pose_err_fun(double *nom_x, double *delta_x, double *out_6586271605818321114);
void pose_inv_err_fun(double *nom_x, double *true_x, double *out_5462827247733156282);
void pose_H_mod_fun(double *state, double *out_2603663633371745212);
void pose_f_fun(double *state, double dt, double *out_8354595571821016433);
void pose_F_fun(double *state, double dt, double *out_8472907892555437029);
void pose_h_4(double *state, double *unused, double *out_9170972311010153691);
void pose_H_4(double *state, double *unused, double *out_4423362359278042073);
void pose_h_10(double *state, double *unused, double *out_3888496863401253673);
void pose_H_10(double *state, double *unused, double *out_3538827496373021983);
void pose_h_13(double *state, double *unused, double *out_1121574126241178976);
void pose_H_13(double *state, double *unused, double *out_1211088533945709272);
void pose_h_14(double *state, double *unused, double *out_5250433830888585960);
void pose_H_14(double *state, double *unused, double *out_460121502938557544);
void pose_predict(double *in_x, double *in_P, double *in_Q, double dt);
}