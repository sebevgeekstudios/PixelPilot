#include "pose.h"

namespace {
#define DIM 18
#define EDIM 18
#define MEDIM 18
typedef void (*Hfun)(double *, double *, double *);
const static double MAHA_THRESH_4 = 7.814727903251177;
const static double MAHA_THRESH_10 = 7.814727903251177;
const static double MAHA_THRESH_13 = 7.814727903251177;
const static double MAHA_THRESH_14 = 7.814727903251177;

/******************************************************************************
 *                      Code generated with SymPy 1.14.0                      *
 *                                                                            *
 *              See http://www.sympy.org/ for more information.               *
 *                                                                            *
 *                         This file is part of 'ekf'                         *
 ******************************************************************************/
void err_fun(double *nom_x, double *delta_x, double *out_6586271605818321114) {
   out_6586271605818321114[0] = delta_x[0] + nom_x[0];
   out_6586271605818321114[1] = delta_x[1] + nom_x[1];
   out_6586271605818321114[2] = delta_x[2] + nom_x[2];
   out_6586271605818321114[3] = delta_x[3] + nom_x[3];
   out_6586271605818321114[4] = delta_x[4] + nom_x[4];
   out_6586271605818321114[5] = delta_x[5] + nom_x[5];
   out_6586271605818321114[6] = delta_x[6] + nom_x[6];
   out_6586271605818321114[7] = delta_x[7] + nom_x[7];
   out_6586271605818321114[8] = delta_x[8] + nom_x[8];
   out_6586271605818321114[9] = delta_x[9] + nom_x[9];
   out_6586271605818321114[10] = delta_x[10] + nom_x[10];
   out_6586271605818321114[11] = delta_x[11] + nom_x[11];
   out_6586271605818321114[12] = delta_x[12] + nom_x[12];
   out_6586271605818321114[13] = delta_x[13] + nom_x[13];
   out_6586271605818321114[14] = delta_x[14] + nom_x[14];
   out_6586271605818321114[15] = delta_x[15] + nom_x[15];
   out_6586271605818321114[16] = delta_x[16] + nom_x[16];
   out_6586271605818321114[17] = delta_x[17] + nom_x[17];
}
void inv_err_fun(double *nom_x, double *true_x, double *out_5462827247733156282) {
   out_5462827247733156282[0] = -nom_x[0] + true_x[0];
   out_5462827247733156282[1] = -nom_x[1] + true_x[1];
   out_5462827247733156282[2] = -nom_x[2] + true_x[2];
   out_5462827247733156282[3] = -nom_x[3] + true_x[3];
   out_5462827247733156282[4] = -nom_x[4] + true_x[4];
   out_5462827247733156282[5] = -nom_x[5] + true_x[5];
   out_5462827247733156282[6] = -nom_x[6] + true_x[6];
   out_5462827247733156282[7] = -nom_x[7] + true_x[7];
   out_5462827247733156282[8] = -nom_x[8] + true_x[8];
   out_5462827247733156282[9] = -nom_x[9] + true_x[9];
   out_5462827247733156282[10] = -nom_x[10] + true_x[10];
   out_5462827247733156282[11] = -nom_x[11] + true_x[11];
   out_5462827247733156282[12] = -nom_x[12] + true_x[12];
   out_5462827247733156282[13] = -nom_x[13] + true_x[13];
   out_5462827247733156282[14] = -nom_x[14] + true_x[14];
   out_5462827247733156282[15] = -nom_x[15] + true_x[15];
   out_5462827247733156282[16] = -nom_x[16] + true_x[16];
   out_5462827247733156282[17] = -nom_x[17] + true_x[17];
}
void H_mod_fun(double *state, double *out_2603663633371745212) {
   out_2603663633371745212[0] = 1.0;
   out_2603663633371745212[1] = 0.0;
   out_2603663633371745212[2] = 0.0;
   out_2603663633371745212[3] = 0.0;
   out_2603663633371745212[4] = 0.0;
   out_2603663633371745212[5] = 0.0;
   out_2603663633371745212[6] = 0.0;
   out_2603663633371745212[7] = 0.0;
   out_2603663633371745212[8] = 0.0;
   out_2603663633371745212[9] = 0.0;
   out_2603663633371745212[10] = 0.0;
   out_2603663633371745212[11] = 0.0;
   out_2603663633371745212[12] = 0.0;
   out_2603663633371745212[13] = 0.0;
   out_2603663633371745212[14] = 0.0;
   out_2603663633371745212[15] = 0.0;
   out_2603663633371745212[16] = 0.0;
   out_2603663633371745212[17] = 0.0;
   out_2603663633371745212[18] = 0.0;
   out_2603663633371745212[19] = 1.0;
   out_2603663633371745212[20] = 0.0;
   out_2603663633371745212[21] = 0.0;
   out_2603663633371745212[22] = 0.0;
   out_2603663633371745212[23] = 0.0;
   out_2603663633371745212[24] = 0.0;
   out_2603663633371745212[25] = 0.0;
   out_2603663633371745212[26] = 0.0;
   out_2603663633371745212[27] = 0.0;
   out_2603663633371745212[28] = 0.0;
   out_2603663633371745212[29] = 0.0;
   out_2603663633371745212[30] = 0.0;
   out_2603663633371745212[31] = 0.0;
   out_2603663633371745212[32] = 0.0;
   out_2603663633371745212[33] = 0.0;
   out_2603663633371745212[34] = 0.0;
   out_2603663633371745212[35] = 0.0;
   out_2603663633371745212[36] = 0.0;
   out_2603663633371745212[37] = 0.0;
   out_2603663633371745212[38] = 1.0;
   out_2603663633371745212[39] = 0.0;
   out_2603663633371745212[40] = 0.0;
   out_2603663633371745212[41] = 0.0;
   out_2603663633371745212[42] = 0.0;
   out_2603663633371745212[43] = 0.0;
   out_2603663633371745212[44] = 0.0;
   out_2603663633371745212[45] = 0.0;
   out_2603663633371745212[46] = 0.0;
   out_2603663633371745212[47] = 0.0;
   out_2603663633371745212[48] = 0.0;
   out_2603663633371745212[49] = 0.0;
   out_2603663633371745212[50] = 0.0;
   out_2603663633371745212[51] = 0.0;
   out_2603663633371745212[52] = 0.0;
   out_2603663633371745212[53] = 0.0;
   out_2603663633371745212[54] = 0.0;
   out_2603663633371745212[55] = 0.0;
   out_2603663633371745212[56] = 0.0;
   out_2603663633371745212[57] = 1.0;
   out_2603663633371745212[58] = 0.0;
   out_2603663633371745212[59] = 0.0;
   out_2603663633371745212[60] = 0.0;
   out_2603663633371745212[61] = 0.0;
   out_2603663633371745212[62] = 0.0;
   out_2603663633371745212[63] = 0.0;
   out_2603663633371745212[64] = 0.0;
   out_2603663633371745212[65] = 0.0;
   out_2603663633371745212[66] = 0.0;
   out_2603663633371745212[67] = 0.0;
   out_2603663633371745212[68] = 0.0;
   out_2603663633371745212[69] = 0.0;
   out_2603663633371745212[70] = 0.0;
   out_2603663633371745212[71] = 0.0;
   out_2603663633371745212[72] = 0.0;
   out_2603663633371745212[73] = 0.0;
   out_2603663633371745212[74] = 0.0;
   out_2603663633371745212[75] = 0.0;
   out_2603663633371745212[76] = 1.0;
   out_2603663633371745212[77] = 0.0;
   out_2603663633371745212[78] = 0.0;
   out_2603663633371745212[79] = 0.0;
   out_2603663633371745212[80] = 0.0;
   out_2603663633371745212[81] = 0.0;
   out_2603663633371745212[82] = 0.0;
   out_2603663633371745212[83] = 0.0;
   out_2603663633371745212[84] = 0.0;
   out_2603663633371745212[85] = 0.0;
   out_2603663633371745212[86] = 0.0;
   out_2603663633371745212[87] = 0.0;
   out_2603663633371745212[88] = 0.0;
   out_2603663633371745212[89] = 0.0;
   out_2603663633371745212[90] = 0.0;
   out_2603663633371745212[91] = 0.0;
   out_2603663633371745212[92] = 0.0;
   out_2603663633371745212[93] = 0.0;
   out_2603663633371745212[94] = 0.0;
   out_2603663633371745212[95] = 1.0;
   out_2603663633371745212[96] = 0.0;
   out_2603663633371745212[97] = 0.0;
   out_2603663633371745212[98] = 0.0;
   out_2603663633371745212[99] = 0.0;
   out_2603663633371745212[100] = 0.0;
   out_2603663633371745212[101] = 0.0;
   out_2603663633371745212[102] = 0.0;
   out_2603663633371745212[103] = 0.0;
   out_2603663633371745212[104] = 0.0;
   out_2603663633371745212[105] = 0.0;
   out_2603663633371745212[106] = 0.0;
   out_2603663633371745212[107] = 0.0;
   out_2603663633371745212[108] = 0.0;
   out_2603663633371745212[109] = 0.0;
   out_2603663633371745212[110] = 0.0;
   out_2603663633371745212[111] = 0.0;
   out_2603663633371745212[112] = 0.0;
   out_2603663633371745212[113] = 0.0;
   out_2603663633371745212[114] = 1.0;
   out_2603663633371745212[115] = 0.0;
   out_2603663633371745212[116] = 0.0;
   out_2603663633371745212[117] = 0.0;
   out_2603663633371745212[118] = 0.0;
   out_2603663633371745212[119] = 0.0;
   out_2603663633371745212[120] = 0.0;
   out_2603663633371745212[121] = 0.0;
   out_2603663633371745212[122] = 0.0;
   out_2603663633371745212[123] = 0.0;
   out_2603663633371745212[124] = 0.0;
   out_2603663633371745212[125] = 0.0;
   out_2603663633371745212[126] = 0.0;
   out_2603663633371745212[127] = 0.0;
   out_2603663633371745212[128] = 0.0;
   out_2603663633371745212[129] = 0.0;
   out_2603663633371745212[130] = 0.0;
   out_2603663633371745212[131] = 0.0;
   out_2603663633371745212[132] = 0.0;
   out_2603663633371745212[133] = 1.0;
   out_2603663633371745212[134] = 0.0;
   out_2603663633371745212[135] = 0.0;
   out_2603663633371745212[136] = 0.0;
   out_2603663633371745212[137] = 0.0;
   out_2603663633371745212[138] = 0.0;
   out_2603663633371745212[139] = 0.0;
   out_2603663633371745212[140] = 0.0;
   out_2603663633371745212[141] = 0.0;
   out_2603663633371745212[142] = 0.0;
   out_2603663633371745212[143] = 0.0;
   out_2603663633371745212[144] = 0.0;
   out_2603663633371745212[145] = 0.0;
   out_2603663633371745212[146] = 0.0;
   out_2603663633371745212[147] = 0.0;
   out_2603663633371745212[148] = 0.0;
   out_2603663633371745212[149] = 0.0;
   out_2603663633371745212[150] = 0.0;
   out_2603663633371745212[151] = 0.0;
   out_2603663633371745212[152] = 1.0;
   out_2603663633371745212[153] = 0.0;
   out_2603663633371745212[154] = 0.0;
   out_2603663633371745212[155] = 0.0;
   out_2603663633371745212[156] = 0.0;
   out_2603663633371745212[157] = 0.0;
   out_2603663633371745212[158] = 0.0;
   out_2603663633371745212[159] = 0.0;
   out_2603663633371745212[160] = 0.0;
   out_2603663633371745212[161] = 0.0;
   out_2603663633371745212[162] = 0.0;
   out_2603663633371745212[163] = 0.0;
   out_2603663633371745212[164] = 0.0;
   out_2603663633371745212[165] = 0.0;
   out_2603663633371745212[166] = 0.0;
   out_2603663633371745212[167] = 0.0;
   out_2603663633371745212[168] = 0.0;
   out_2603663633371745212[169] = 0.0;
   out_2603663633371745212[170] = 0.0;
   out_2603663633371745212[171] = 1.0;
   out_2603663633371745212[172] = 0.0;
   out_2603663633371745212[173] = 0.0;
   out_2603663633371745212[174] = 0.0;
   out_2603663633371745212[175] = 0.0;
   out_2603663633371745212[176] = 0.0;
   out_2603663633371745212[177] = 0.0;
   out_2603663633371745212[178] = 0.0;
   out_2603663633371745212[179] = 0.0;
   out_2603663633371745212[180] = 0.0;
   out_2603663633371745212[181] = 0.0;
   out_2603663633371745212[182] = 0.0;
   out_2603663633371745212[183] = 0.0;
   out_2603663633371745212[184] = 0.0;
   out_2603663633371745212[185] = 0.0;
   out_2603663633371745212[186] = 0.0;
   out_2603663633371745212[187] = 0.0;
   out_2603663633371745212[188] = 0.0;
   out_2603663633371745212[189] = 0.0;
   out_2603663633371745212[190] = 1.0;
   out_2603663633371745212[191] = 0.0;
   out_2603663633371745212[192] = 0.0;
   out_2603663633371745212[193] = 0.0;
   out_2603663633371745212[194] = 0.0;
   out_2603663633371745212[195] = 0.0;
   out_2603663633371745212[196] = 0.0;
   out_2603663633371745212[197] = 0.0;
   out_2603663633371745212[198] = 0.0;
   out_2603663633371745212[199] = 0.0;
   out_2603663633371745212[200] = 0.0;
   out_2603663633371745212[201] = 0.0;
   out_2603663633371745212[202] = 0.0;
   out_2603663633371745212[203] = 0.0;
   out_2603663633371745212[204] = 0.0;
   out_2603663633371745212[205] = 0.0;
   out_2603663633371745212[206] = 0.0;
   out_2603663633371745212[207] = 0.0;
   out_2603663633371745212[208] = 0.0;
   out_2603663633371745212[209] = 1.0;
   out_2603663633371745212[210] = 0.0;
   out_2603663633371745212[211] = 0.0;
   out_2603663633371745212[212] = 0.0;
   out_2603663633371745212[213] = 0.0;
   out_2603663633371745212[214] = 0.0;
   out_2603663633371745212[215] = 0.0;
   out_2603663633371745212[216] = 0.0;
   out_2603663633371745212[217] = 0.0;
   out_2603663633371745212[218] = 0.0;
   out_2603663633371745212[219] = 0.0;
   out_2603663633371745212[220] = 0.0;
   out_2603663633371745212[221] = 0.0;
   out_2603663633371745212[222] = 0.0;
   out_2603663633371745212[223] = 0.0;
   out_2603663633371745212[224] = 0.0;
   out_2603663633371745212[225] = 0.0;
   out_2603663633371745212[226] = 0.0;
   out_2603663633371745212[227] = 0.0;
   out_2603663633371745212[228] = 1.0;
   out_2603663633371745212[229] = 0.0;
   out_2603663633371745212[230] = 0.0;
   out_2603663633371745212[231] = 0.0;
   out_2603663633371745212[232] = 0.0;
   out_2603663633371745212[233] = 0.0;
   out_2603663633371745212[234] = 0.0;
   out_2603663633371745212[235] = 0.0;
   out_2603663633371745212[236] = 0.0;
   out_2603663633371745212[237] = 0.0;
   out_2603663633371745212[238] = 0.0;
   out_2603663633371745212[239] = 0.0;
   out_2603663633371745212[240] = 0.0;
   out_2603663633371745212[241] = 0.0;
   out_2603663633371745212[242] = 0.0;
   out_2603663633371745212[243] = 0.0;
   out_2603663633371745212[244] = 0.0;
   out_2603663633371745212[245] = 0.0;
   out_2603663633371745212[246] = 0.0;
   out_2603663633371745212[247] = 1.0;
   out_2603663633371745212[248] = 0.0;
   out_2603663633371745212[249] = 0.0;
   out_2603663633371745212[250] = 0.0;
   out_2603663633371745212[251] = 0.0;
   out_2603663633371745212[252] = 0.0;
   out_2603663633371745212[253] = 0.0;
   out_2603663633371745212[254] = 0.0;
   out_2603663633371745212[255] = 0.0;
   out_2603663633371745212[256] = 0.0;
   out_2603663633371745212[257] = 0.0;
   out_2603663633371745212[258] = 0.0;
   out_2603663633371745212[259] = 0.0;
   out_2603663633371745212[260] = 0.0;
   out_2603663633371745212[261] = 0.0;
   out_2603663633371745212[262] = 0.0;
   out_2603663633371745212[263] = 0.0;
   out_2603663633371745212[264] = 0.0;
   out_2603663633371745212[265] = 0.0;
   out_2603663633371745212[266] = 1.0;
   out_2603663633371745212[267] = 0.0;
   out_2603663633371745212[268] = 0.0;
   out_2603663633371745212[269] = 0.0;
   out_2603663633371745212[270] = 0.0;
   out_2603663633371745212[271] = 0.0;
   out_2603663633371745212[272] = 0.0;
   out_2603663633371745212[273] = 0.0;
   out_2603663633371745212[274] = 0.0;
   out_2603663633371745212[275] = 0.0;
   out_2603663633371745212[276] = 0.0;
   out_2603663633371745212[277] = 0.0;
   out_2603663633371745212[278] = 0.0;
   out_2603663633371745212[279] = 0.0;
   out_2603663633371745212[280] = 0.0;
   out_2603663633371745212[281] = 0.0;
   out_2603663633371745212[282] = 0.0;
   out_2603663633371745212[283] = 0.0;
   out_2603663633371745212[284] = 0.0;
   out_2603663633371745212[285] = 1.0;
   out_2603663633371745212[286] = 0.0;
   out_2603663633371745212[287] = 0.0;
   out_2603663633371745212[288] = 0.0;
   out_2603663633371745212[289] = 0.0;
   out_2603663633371745212[290] = 0.0;
   out_2603663633371745212[291] = 0.0;
   out_2603663633371745212[292] = 0.0;
   out_2603663633371745212[293] = 0.0;
   out_2603663633371745212[294] = 0.0;
   out_2603663633371745212[295] = 0.0;
   out_2603663633371745212[296] = 0.0;
   out_2603663633371745212[297] = 0.0;
   out_2603663633371745212[298] = 0.0;
   out_2603663633371745212[299] = 0.0;
   out_2603663633371745212[300] = 0.0;
   out_2603663633371745212[301] = 0.0;
   out_2603663633371745212[302] = 0.0;
   out_2603663633371745212[303] = 0.0;
   out_2603663633371745212[304] = 1.0;
   out_2603663633371745212[305] = 0.0;
   out_2603663633371745212[306] = 0.0;
   out_2603663633371745212[307] = 0.0;
   out_2603663633371745212[308] = 0.0;
   out_2603663633371745212[309] = 0.0;
   out_2603663633371745212[310] = 0.0;
   out_2603663633371745212[311] = 0.0;
   out_2603663633371745212[312] = 0.0;
   out_2603663633371745212[313] = 0.0;
   out_2603663633371745212[314] = 0.0;
   out_2603663633371745212[315] = 0.0;
   out_2603663633371745212[316] = 0.0;
   out_2603663633371745212[317] = 0.0;
   out_2603663633371745212[318] = 0.0;
   out_2603663633371745212[319] = 0.0;
   out_2603663633371745212[320] = 0.0;
   out_2603663633371745212[321] = 0.0;
   out_2603663633371745212[322] = 0.0;
   out_2603663633371745212[323] = 1.0;
}
void f_fun(double *state, double dt, double *out_8354595571821016433) {
   out_8354595571821016433[0] = atan2((sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) - (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) + sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), -(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]));
   out_8354595571821016433[1] = asin(sin(dt*state[7])*cos(state[0])*cos(state[1]) - sin(dt*state[8])*sin(state[0])*cos(dt*state[7])*cos(state[1]) + sin(state[1])*cos(dt*state[7])*cos(dt*state[8]));
   out_8354595571821016433[2] = atan2(-(-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) + sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]), -(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]));
   out_8354595571821016433[3] = dt*state[12] + state[3];
   out_8354595571821016433[4] = dt*state[13] + state[4];
   out_8354595571821016433[5] = dt*state[14] + state[5];
   out_8354595571821016433[6] = state[6];
   out_8354595571821016433[7] = state[7];
   out_8354595571821016433[8] = state[8];
   out_8354595571821016433[9] = state[9];
   out_8354595571821016433[10] = state[10];
   out_8354595571821016433[11] = state[11];
   out_8354595571821016433[12] = state[12];
   out_8354595571821016433[13] = state[13];
   out_8354595571821016433[14] = state[14];
   out_8354595571821016433[15] = state[15];
   out_8354595571821016433[16] = state[16];
   out_8354595571821016433[17] = state[17];
}
void F_fun(double *state, double dt, double *out_8472907892555437029) {
   out_8472907892555437029[0] = ((-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*cos(state[0])*cos(state[1]) - sin(state[0])*cos(dt*state[6])*cos(dt*state[7])*cos(state[1]))*(-(sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) + (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) - sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]))/(pow(-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2) + pow((sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) - (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) + sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2)) + ((sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*cos(state[0])*cos(state[1]) - sin(dt*state[6])*sin(state[0])*cos(dt*state[7])*cos(state[1]))*(-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]))/(pow(-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2) + pow((sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) - (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) + sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2));
   out_8472907892555437029[1] = ((-sin(dt*state[6])*sin(dt*state[8]) - sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*cos(state[1]) - (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*sin(state[1]) - sin(state[1])*cos(dt*state[6])*cos(dt*state[7])*cos(state[0]))*(-(sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) + (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) - sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]))/(pow(-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2) + pow((sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) - (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) + sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2)) + (-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]))*(-(sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*sin(state[1]) + (-sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) + sin(dt*state[8])*cos(dt*state[6]))*cos(state[1]) - sin(dt*state[6])*sin(state[1])*cos(dt*state[7])*cos(state[0]))/(pow(-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2) + pow((sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) - (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) + sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2));
   out_8472907892555437029[2] = 0;
   out_8472907892555437029[3] = 0;
   out_8472907892555437029[4] = 0;
   out_8472907892555437029[5] = 0;
   out_8472907892555437029[6] = (-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]))*(dt*cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]) + (-dt*sin(dt*state[6])*sin(dt*state[8]) - dt*sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-dt*sin(dt*state[6])*cos(dt*state[8]) + dt*sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]))/(pow(-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2) + pow((sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) - (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) + sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2)) + (-(sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) + (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) - sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]))*(-dt*sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]) + (-dt*sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) - dt*cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) + (dt*sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - dt*sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]))/(pow(-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2) + pow((sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) - (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) + sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2));
   out_8472907892555437029[7] = (-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]))*(-dt*sin(dt*state[6])*sin(dt*state[7])*cos(state[0])*cos(state[1]) + dt*sin(dt*state[6])*sin(dt*state[8])*sin(state[0])*cos(dt*state[7])*cos(state[1]) - dt*sin(dt*state[6])*sin(state[1])*cos(dt*state[7])*cos(dt*state[8]))/(pow(-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2) + pow((sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) - (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) + sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2)) + (-(sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) + (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) - sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]))*(-dt*sin(dt*state[7])*cos(dt*state[6])*cos(state[0])*cos(state[1]) + dt*sin(dt*state[8])*sin(state[0])*cos(dt*state[6])*cos(dt*state[7])*cos(state[1]) - dt*sin(state[1])*cos(dt*state[6])*cos(dt*state[7])*cos(dt*state[8]))/(pow(-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2) + pow((sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) - (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) + sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2));
   out_8472907892555437029[8] = ((dt*sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + dt*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (dt*sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - dt*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]))*(-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]))/(pow(-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2) + pow((sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) - (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) + sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2)) + ((dt*sin(dt*state[6])*sin(dt*state[8]) + dt*sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) + (-dt*sin(dt*state[6])*cos(dt*state[8]) + dt*sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]))*(-(sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) + (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) - sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]))/(pow(-(sin(dt*state[6])*sin(dt*state[8]) + sin(dt*state[7])*cos(dt*state[6])*cos(dt*state[8]))*sin(state[1]) + (-sin(dt*state[6])*cos(dt*state[8]) + sin(dt*state[7])*sin(dt*state[8])*cos(dt*state[6]))*sin(state[0])*cos(state[1]) + cos(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2) + pow((sin(dt*state[6])*sin(dt*state[7])*sin(dt*state[8]) + cos(dt*state[6])*cos(dt*state[8]))*sin(state[0])*cos(state[1]) - (sin(dt*state[6])*sin(dt*state[7])*cos(dt*state[8]) - sin(dt*state[8])*cos(dt*state[6]))*sin(state[1]) + sin(dt*state[6])*cos(dt*state[7])*cos(state[0])*cos(state[1]), 2));
   out_8472907892555437029[9] = 0;
   out_8472907892555437029[10] = 0;
   out_8472907892555437029[11] = 0;
   out_8472907892555437029[12] = 0;
   out_8472907892555437029[13] = 0;
   out_8472907892555437029[14] = 0;
   out_8472907892555437029[15] = 0;
   out_8472907892555437029[16] = 0;
   out_8472907892555437029[17] = 0;
   out_8472907892555437029[18] = (-sin(dt*state[7])*sin(state[0])*cos(state[1]) - sin(dt*state[8])*cos(dt*state[7])*cos(state[0])*cos(state[1]))/sqrt(1 - pow(sin(dt*state[7])*cos(state[0])*cos(state[1]) - sin(dt*state[8])*sin(state[0])*cos(dt*state[7])*cos(state[1]) + sin(state[1])*cos(dt*state[7])*cos(dt*state[8]), 2));
   out_8472907892555437029[19] = (-sin(dt*state[7])*sin(state[1])*cos(state[0]) + sin(dt*state[8])*sin(state[0])*sin(state[1])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1]))/sqrt(1 - pow(sin(dt*state[7])*cos(state[0])*cos(state[1]) - sin(dt*state[8])*sin(state[0])*cos(dt*state[7])*cos(state[1]) + sin(state[1])*cos(dt*state[7])*cos(dt*state[8]), 2));
   out_8472907892555437029[20] = 0;
   out_8472907892555437029[21] = 0;
   out_8472907892555437029[22] = 0;
   out_8472907892555437029[23] = 0;
   out_8472907892555437029[24] = 0;
   out_8472907892555437029[25] = (dt*sin(dt*state[7])*sin(dt*state[8])*sin(state[0])*cos(state[1]) - dt*sin(dt*state[7])*sin(state[1])*cos(dt*state[8]) + dt*cos(dt*state[7])*cos(state[0])*cos(state[1]))/sqrt(1 - pow(sin(dt*state[7])*cos(state[0])*cos(state[1]) - sin(dt*state[8])*sin(state[0])*cos(dt*state[7])*cos(state[1]) + sin(state[1])*cos(dt*state[7])*cos(dt*state[8]), 2));
   out_8472907892555437029[26] = (-dt*sin(dt*state[8])*sin(state[1])*cos(dt*state[7]) - dt*sin(state[0])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]))/sqrt(1 - pow(sin(dt*state[7])*cos(state[0])*cos(state[1]) - sin(dt*state[8])*sin(state[0])*cos(dt*state[7])*cos(state[1]) + sin(state[1])*cos(dt*state[7])*cos(dt*state[8]), 2));
   out_8472907892555437029[27] = 0;
   out_8472907892555437029[28] = 0;
   out_8472907892555437029[29] = 0;
   out_8472907892555437029[30] = 0;
   out_8472907892555437029[31] = 0;
   out_8472907892555437029[32] = 0;
   out_8472907892555437029[33] = 0;
   out_8472907892555437029[34] = 0;
   out_8472907892555437029[35] = 0;
   out_8472907892555437029[36] = ((sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[7]))*((-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) - (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) - sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]))/(pow(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]), 2) + pow(-(-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) + sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]), 2)) + ((-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[7]))*(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]))/(pow(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]), 2) + pow(-(-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) + sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]), 2));
   out_8472907892555437029[37] = (-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]))*(-sin(dt*state[7])*sin(state[2])*cos(state[0])*cos(state[1]) + sin(dt*state[8])*sin(state[0])*sin(state[2])*cos(dt*state[7])*cos(state[1]) - sin(state[1])*sin(state[2])*cos(dt*state[7])*cos(dt*state[8]))/(pow(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]), 2) + pow(-(-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) + sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]), 2)) + ((-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) - (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) - sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]))*(-sin(dt*state[7])*cos(state[0])*cos(state[1])*cos(state[2]) + sin(dt*state[8])*sin(state[0])*cos(dt*state[7])*cos(state[1])*cos(state[2]) - sin(state[1])*cos(dt*state[7])*cos(dt*state[8])*cos(state[2]))/(pow(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]), 2) + pow(-(-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) + sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]), 2));
   out_8472907892555437029[38] = ((-sin(state[0])*sin(state[2]) - sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]))*(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]))/(pow(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]), 2) + pow(-(-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) + sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]), 2)) + ((-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) + (-sin(state[0])*sin(state[1])*sin(state[2]) - cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) - sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]))*((-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) - (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) - sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]))/(pow(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]), 2) + pow(-(-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) + sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]), 2));
   out_8472907892555437029[39] = 0;
   out_8472907892555437029[40] = 0;
   out_8472907892555437029[41] = 0;
   out_8472907892555437029[42] = 0;
   out_8472907892555437029[43] = (-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]))*(dt*(sin(state[0])*cos(state[2]) - sin(state[1])*sin(state[2])*cos(state[0]))*cos(dt*state[7]) - dt*(sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[7])*sin(dt*state[8]) - dt*sin(dt*state[7])*sin(state[2])*cos(dt*state[8])*cos(state[1]))/(pow(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]), 2) + pow(-(-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) + sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]), 2)) + ((-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) - (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) - sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]))*(dt*(-sin(state[0])*sin(state[2]) - sin(state[1])*cos(state[0])*cos(state[2]))*cos(dt*state[7]) - dt*(sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[7])*sin(dt*state[8]) - dt*sin(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]))/(pow(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]), 2) + pow(-(-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) + sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]), 2));
   out_8472907892555437029[44] = (dt*(sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*cos(dt*state[7])*cos(dt*state[8]) - dt*sin(dt*state[8])*sin(state[2])*cos(dt*state[7])*cos(state[1]))*(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]))/(pow(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]), 2) + pow(-(-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) + sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]), 2)) + (dt*(sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*cos(dt*state[7])*cos(dt*state[8]) - dt*sin(dt*state[8])*cos(dt*state[7])*cos(state[1])*cos(state[2]))*((-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) - (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) - sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]))/(pow(-(sin(state[0])*sin(state[2]) + sin(state[1])*cos(state[0])*cos(state[2]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*cos(state[2]) - sin(state[2])*cos(state[0]))*sin(dt*state[8])*cos(dt*state[7]) + cos(dt*state[7])*cos(dt*state[8])*cos(state[1])*cos(state[2]), 2) + pow(-(-sin(state[0])*cos(state[2]) + sin(state[1])*sin(state[2])*cos(state[0]))*sin(dt*state[7]) + (sin(state[0])*sin(state[1])*sin(state[2]) + cos(state[0])*cos(state[2]))*sin(dt*state[8])*cos(dt*state[7]) + sin(state[2])*cos(dt*state[7])*cos(dt*state[8])*cos(state[1]), 2));
   out_8472907892555437029[45] = 0;
   out_8472907892555437029[46] = 0;
   out_8472907892555437029[47] = 0;
   out_8472907892555437029[48] = 0;
   out_8472907892555437029[49] = 0;
   out_8472907892555437029[50] = 0;
   out_8472907892555437029[51] = 0;
   out_8472907892555437029[52] = 0;
   out_8472907892555437029[53] = 0;
   out_8472907892555437029[54] = 0;
   out_8472907892555437029[55] = 0;
   out_8472907892555437029[56] = 0;
   out_8472907892555437029[57] = 1;
   out_8472907892555437029[58] = 0;
   out_8472907892555437029[59] = 0;
   out_8472907892555437029[60] = 0;
   out_8472907892555437029[61] = 0;
   out_8472907892555437029[62] = 0;
   out_8472907892555437029[63] = 0;
   out_8472907892555437029[64] = 0;
   out_8472907892555437029[65] = 0;
   out_8472907892555437029[66] = dt;
   out_8472907892555437029[67] = 0;
   out_8472907892555437029[68] = 0;
   out_8472907892555437029[69] = 0;
   out_8472907892555437029[70] = 0;
   out_8472907892555437029[71] = 0;
   out_8472907892555437029[72] = 0;
   out_8472907892555437029[73] = 0;
   out_8472907892555437029[74] = 0;
   out_8472907892555437029[75] = 0;
   out_8472907892555437029[76] = 1;
   out_8472907892555437029[77] = 0;
   out_8472907892555437029[78] = 0;
   out_8472907892555437029[79] = 0;
   out_8472907892555437029[80] = 0;
   out_8472907892555437029[81] = 0;
   out_8472907892555437029[82] = 0;
   out_8472907892555437029[83] = 0;
   out_8472907892555437029[84] = 0;
   out_8472907892555437029[85] = dt;
   out_8472907892555437029[86] = 0;
   out_8472907892555437029[87] = 0;
   out_8472907892555437029[88] = 0;
   out_8472907892555437029[89] = 0;
   out_8472907892555437029[90] = 0;
   out_8472907892555437029[91] = 0;
   out_8472907892555437029[92] = 0;
   out_8472907892555437029[93] = 0;
   out_8472907892555437029[94] = 0;
   out_8472907892555437029[95] = 1;
   out_8472907892555437029[96] = 0;
   out_8472907892555437029[97] = 0;
   out_8472907892555437029[98] = 0;
   out_8472907892555437029[99] = 0;
   out_8472907892555437029[100] = 0;
   out_8472907892555437029[101] = 0;
   out_8472907892555437029[102] = 0;
   out_8472907892555437029[103] = 0;
   out_8472907892555437029[104] = dt;
   out_8472907892555437029[105] = 0;
   out_8472907892555437029[106] = 0;
   out_8472907892555437029[107] = 0;
   out_8472907892555437029[108] = 0;
   out_8472907892555437029[109] = 0;
   out_8472907892555437029[110] = 0;
   out_8472907892555437029[111] = 0;
   out_8472907892555437029[112] = 0;
   out_8472907892555437029[113] = 0;
   out_8472907892555437029[114] = 1;
   out_8472907892555437029[115] = 0;
   out_8472907892555437029[116] = 0;
   out_8472907892555437029[117] = 0;
   out_8472907892555437029[118] = 0;
   out_8472907892555437029[119] = 0;
   out_8472907892555437029[120] = 0;
   out_8472907892555437029[121] = 0;
   out_8472907892555437029[122] = 0;
   out_8472907892555437029[123] = 0;
   out_8472907892555437029[124] = 0;
   out_8472907892555437029[125] = 0;
   out_8472907892555437029[126] = 0;
   out_8472907892555437029[127] = 0;
   out_8472907892555437029[128] = 0;
   out_8472907892555437029[129] = 0;
   out_8472907892555437029[130] = 0;
   out_8472907892555437029[131] = 0;
   out_8472907892555437029[132] = 0;
   out_8472907892555437029[133] = 1;
   out_8472907892555437029[134] = 0;
   out_8472907892555437029[135] = 0;
   out_8472907892555437029[136] = 0;
   out_8472907892555437029[137] = 0;
   out_8472907892555437029[138] = 0;
   out_8472907892555437029[139] = 0;
   out_8472907892555437029[140] = 0;
   out_8472907892555437029[141] = 0;
   out_8472907892555437029[142] = 0;
   out_8472907892555437029[143] = 0;
   out_8472907892555437029[144] = 0;
   out_8472907892555437029[145] = 0;
   out_8472907892555437029[146] = 0;
   out_8472907892555437029[147] = 0;
   out_8472907892555437029[148] = 0;
   out_8472907892555437029[149] = 0;
   out_8472907892555437029[150] = 0;
   out_8472907892555437029[151] = 0;
   out_8472907892555437029[152] = 1;
   out_8472907892555437029[153] = 0;
   out_8472907892555437029[154] = 0;
   out_8472907892555437029[155] = 0;
   out_8472907892555437029[156] = 0;
   out_8472907892555437029[157] = 0;
   out_8472907892555437029[158] = 0;
   out_8472907892555437029[159] = 0;
   out_8472907892555437029[160] = 0;
   out_8472907892555437029[161] = 0;
   out_8472907892555437029[162] = 0;
   out_8472907892555437029[163] = 0;
   out_8472907892555437029[164] = 0;
   out_8472907892555437029[165] = 0;
   out_8472907892555437029[166] = 0;
   out_8472907892555437029[167] = 0;
   out_8472907892555437029[168] = 0;
   out_8472907892555437029[169] = 0;
   out_8472907892555437029[170] = 0;
   out_8472907892555437029[171] = 1;
   out_8472907892555437029[172] = 0;
   out_8472907892555437029[173] = 0;
   out_8472907892555437029[174] = 0;
   out_8472907892555437029[175] = 0;
   out_8472907892555437029[176] = 0;
   out_8472907892555437029[177] = 0;
   out_8472907892555437029[178] = 0;
   out_8472907892555437029[179] = 0;
   out_8472907892555437029[180] = 0;
   out_8472907892555437029[181] = 0;
   out_8472907892555437029[182] = 0;
   out_8472907892555437029[183] = 0;
   out_8472907892555437029[184] = 0;
   out_8472907892555437029[185] = 0;
   out_8472907892555437029[186] = 0;
   out_8472907892555437029[187] = 0;
   out_8472907892555437029[188] = 0;
   out_8472907892555437029[189] = 0;
   out_8472907892555437029[190] = 1;
   out_8472907892555437029[191] = 0;
   out_8472907892555437029[192] = 0;
   out_8472907892555437029[193] = 0;
   out_8472907892555437029[194] = 0;
   out_8472907892555437029[195] = 0;
   out_8472907892555437029[196] = 0;
   out_8472907892555437029[197] = 0;
   out_8472907892555437029[198] = 0;
   out_8472907892555437029[199] = 0;
   out_8472907892555437029[200] = 0;
   out_8472907892555437029[201] = 0;
   out_8472907892555437029[202] = 0;
   out_8472907892555437029[203] = 0;
   out_8472907892555437029[204] = 0;
   out_8472907892555437029[205] = 0;
   out_8472907892555437029[206] = 0;
   out_8472907892555437029[207] = 0;
   out_8472907892555437029[208] = 0;
   out_8472907892555437029[209] = 1;
   out_8472907892555437029[210] = 0;
   out_8472907892555437029[211] = 0;
   out_8472907892555437029[212] = 0;
   out_8472907892555437029[213] = 0;
   out_8472907892555437029[214] = 0;
   out_8472907892555437029[215] = 0;
   out_8472907892555437029[216] = 0;
   out_8472907892555437029[217] = 0;
   out_8472907892555437029[218] = 0;
   out_8472907892555437029[219] = 0;
   out_8472907892555437029[220] = 0;
   out_8472907892555437029[221] = 0;
   out_8472907892555437029[222] = 0;
   out_8472907892555437029[223] = 0;
   out_8472907892555437029[224] = 0;
   out_8472907892555437029[225] = 0;
   out_8472907892555437029[226] = 0;
   out_8472907892555437029[227] = 0;
   out_8472907892555437029[228] = 1;
   out_8472907892555437029[229] = 0;
   out_8472907892555437029[230] = 0;
   out_8472907892555437029[231] = 0;
   out_8472907892555437029[232] = 0;
   out_8472907892555437029[233] = 0;
   out_8472907892555437029[234] = 0;
   out_8472907892555437029[235] = 0;
   out_8472907892555437029[236] = 0;
   out_8472907892555437029[237] = 0;
   out_8472907892555437029[238] = 0;
   out_8472907892555437029[239] = 0;
   out_8472907892555437029[240] = 0;
   out_8472907892555437029[241] = 0;
   out_8472907892555437029[242] = 0;
   out_8472907892555437029[243] = 0;
   out_8472907892555437029[244] = 0;
   out_8472907892555437029[245] = 0;
   out_8472907892555437029[246] = 0;
   out_8472907892555437029[247] = 1;
   out_8472907892555437029[248] = 0;
   out_8472907892555437029[249] = 0;
   out_8472907892555437029[250] = 0;
   out_8472907892555437029[251] = 0;
   out_8472907892555437029[252] = 0;
   out_8472907892555437029[253] = 0;
   out_8472907892555437029[254] = 0;
   out_8472907892555437029[255] = 0;
   out_8472907892555437029[256] = 0;
   out_8472907892555437029[257] = 0;
   out_8472907892555437029[258] = 0;
   out_8472907892555437029[259] = 0;
   out_8472907892555437029[260] = 0;
   out_8472907892555437029[261] = 0;
   out_8472907892555437029[262] = 0;
   out_8472907892555437029[263] = 0;
   out_8472907892555437029[264] = 0;
   out_8472907892555437029[265] = 0;
   out_8472907892555437029[266] = 1;
   out_8472907892555437029[267] = 0;
   out_8472907892555437029[268] = 0;
   out_8472907892555437029[269] = 0;
   out_8472907892555437029[270] = 0;
   out_8472907892555437029[271] = 0;
   out_8472907892555437029[272] = 0;
   out_8472907892555437029[273] = 0;
   out_8472907892555437029[274] = 0;
   out_8472907892555437029[275] = 0;
   out_8472907892555437029[276] = 0;
   out_8472907892555437029[277] = 0;
   out_8472907892555437029[278] = 0;
   out_8472907892555437029[279] = 0;
   out_8472907892555437029[280] = 0;
   out_8472907892555437029[281] = 0;
   out_8472907892555437029[282] = 0;
   out_8472907892555437029[283] = 0;
   out_8472907892555437029[284] = 0;
   out_8472907892555437029[285] = 1;
   out_8472907892555437029[286] = 0;
   out_8472907892555437029[287] = 0;
   out_8472907892555437029[288] = 0;
   out_8472907892555437029[289] = 0;
   out_8472907892555437029[290] = 0;
   out_8472907892555437029[291] = 0;
   out_8472907892555437029[292] = 0;
   out_8472907892555437029[293] = 0;
   out_8472907892555437029[294] = 0;
   out_8472907892555437029[295] = 0;
   out_8472907892555437029[296] = 0;
   out_8472907892555437029[297] = 0;
   out_8472907892555437029[298] = 0;
   out_8472907892555437029[299] = 0;
   out_8472907892555437029[300] = 0;
   out_8472907892555437029[301] = 0;
   out_8472907892555437029[302] = 0;
   out_8472907892555437029[303] = 0;
   out_8472907892555437029[304] = 1;
   out_8472907892555437029[305] = 0;
   out_8472907892555437029[306] = 0;
   out_8472907892555437029[307] = 0;
   out_8472907892555437029[308] = 0;
   out_8472907892555437029[309] = 0;
   out_8472907892555437029[310] = 0;
   out_8472907892555437029[311] = 0;
   out_8472907892555437029[312] = 0;
   out_8472907892555437029[313] = 0;
   out_8472907892555437029[314] = 0;
   out_8472907892555437029[315] = 0;
   out_8472907892555437029[316] = 0;
   out_8472907892555437029[317] = 0;
   out_8472907892555437029[318] = 0;
   out_8472907892555437029[319] = 0;
   out_8472907892555437029[320] = 0;
   out_8472907892555437029[321] = 0;
   out_8472907892555437029[322] = 0;
   out_8472907892555437029[323] = 1;
}
void h_4(double *state, double *unused, double *out_9170972311010153691) {
   out_9170972311010153691[0] = state[6] + state[9];
   out_9170972311010153691[1] = state[7] + state[10];
   out_9170972311010153691[2] = state[8] + state[11];
}
void H_4(double *state, double *unused, double *out_4423362359278042073) {
   out_4423362359278042073[0] = 0;
   out_4423362359278042073[1] = 0;
   out_4423362359278042073[2] = 0;
   out_4423362359278042073[3] = 0;
   out_4423362359278042073[4] = 0;
   out_4423362359278042073[5] = 0;
   out_4423362359278042073[6] = 1;
   out_4423362359278042073[7] = 0;
   out_4423362359278042073[8] = 0;
   out_4423362359278042073[9] = 1;
   out_4423362359278042073[10] = 0;
   out_4423362359278042073[11] = 0;
   out_4423362359278042073[12] = 0;
   out_4423362359278042073[13] = 0;
   out_4423362359278042073[14] = 0;
   out_4423362359278042073[15] = 0;
   out_4423362359278042073[16] = 0;
   out_4423362359278042073[17] = 0;
   out_4423362359278042073[18] = 0;
   out_4423362359278042073[19] = 0;
   out_4423362359278042073[20] = 0;
   out_4423362359278042073[21] = 0;
   out_4423362359278042073[22] = 0;
   out_4423362359278042073[23] = 0;
   out_4423362359278042073[24] = 0;
   out_4423362359278042073[25] = 1;
   out_4423362359278042073[26] = 0;
   out_4423362359278042073[27] = 0;
   out_4423362359278042073[28] = 1;
   out_4423362359278042073[29] = 0;
   out_4423362359278042073[30] = 0;
   out_4423362359278042073[31] = 0;
   out_4423362359278042073[32] = 0;
   out_4423362359278042073[33] = 0;
   out_4423362359278042073[34] = 0;
   out_4423362359278042073[35] = 0;
   out_4423362359278042073[36] = 0;
   out_4423362359278042073[37] = 0;
   out_4423362359278042073[38] = 0;
   out_4423362359278042073[39] = 0;
   out_4423362359278042073[40] = 0;
   out_4423362359278042073[41] = 0;
   out_4423362359278042073[42] = 0;
   out_4423362359278042073[43] = 0;
   out_4423362359278042073[44] = 1;
   out_4423362359278042073[45] = 0;
   out_4423362359278042073[46] = 0;
   out_4423362359278042073[47] = 1;
   out_4423362359278042073[48] = 0;
   out_4423362359278042073[49] = 0;
   out_4423362359278042073[50] = 0;
   out_4423362359278042073[51] = 0;
   out_4423362359278042073[52] = 0;
   out_4423362359278042073[53] = 0;
}
void h_10(double *state, double *unused, double *out_3888496863401253673) {
   out_3888496863401253673[0] = 9.8100000000000005*sin(state[1]) - state[4]*state[8] + state[5]*state[7] + state[12] + state[15];
   out_3888496863401253673[1] = -9.8100000000000005*sin(state[0])*cos(state[1]) + state[3]*state[8] - state[5]*state[6] + state[13] + state[16];
   out_3888496863401253673[2] = -9.8100000000000005*cos(state[0])*cos(state[1]) - state[3]*state[7] + state[4]*state[6] + state[14] + state[17];
}
void H_10(double *state, double *unused, double *out_3538827496373021983) {
   out_3538827496373021983[0] = 0;
   out_3538827496373021983[1] = 9.8100000000000005*cos(state[1]);
   out_3538827496373021983[2] = 0;
   out_3538827496373021983[3] = 0;
   out_3538827496373021983[4] = -state[8];
   out_3538827496373021983[5] = state[7];
   out_3538827496373021983[6] = 0;
   out_3538827496373021983[7] = state[5];
   out_3538827496373021983[8] = -state[4];
   out_3538827496373021983[9] = 0;
   out_3538827496373021983[10] = 0;
   out_3538827496373021983[11] = 0;
   out_3538827496373021983[12] = 1;
   out_3538827496373021983[13] = 0;
   out_3538827496373021983[14] = 0;
   out_3538827496373021983[15] = 1;
   out_3538827496373021983[16] = 0;
   out_3538827496373021983[17] = 0;
   out_3538827496373021983[18] = -9.8100000000000005*cos(state[0])*cos(state[1]);
   out_3538827496373021983[19] = 9.8100000000000005*sin(state[0])*sin(state[1]);
   out_3538827496373021983[20] = 0;
   out_3538827496373021983[21] = state[8];
   out_3538827496373021983[22] = 0;
   out_3538827496373021983[23] = -state[6];
   out_3538827496373021983[24] = -state[5];
   out_3538827496373021983[25] = 0;
   out_3538827496373021983[26] = state[3];
   out_3538827496373021983[27] = 0;
   out_3538827496373021983[28] = 0;
   out_3538827496373021983[29] = 0;
   out_3538827496373021983[30] = 0;
   out_3538827496373021983[31] = 1;
   out_3538827496373021983[32] = 0;
   out_3538827496373021983[33] = 0;
   out_3538827496373021983[34] = 1;
   out_3538827496373021983[35] = 0;
   out_3538827496373021983[36] = 9.8100000000000005*sin(state[0])*cos(state[1]);
   out_3538827496373021983[37] = 9.8100000000000005*sin(state[1])*cos(state[0]);
   out_3538827496373021983[38] = 0;
   out_3538827496373021983[39] = -state[7];
   out_3538827496373021983[40] = state[6];
   out_3538827496373021983[41] = 0;
   out_3538827496373021983[42] = state[4];
   out_3538827496373021983[43] = -state[3];
   out_3538827496373021983[44] = 0;
   out_3538827496373021983[45] = 0;
   out_3538827496373021983[46] = 0;
   out_3538827496373021983[47] = 0;
   out_3538827496373021983[48] = 0;
   out_3538827496373021983[49] = 0;
   out_3538827496373021983[50] = 1;
   out_3538827496373021983[51] = 0;
   out_3538827496373021983[52] = 0;
   out_3538827496373021983[53] = 1;
}
void h_13(double *state, double *unused, double *out_1121574126241178976) {
   out_1121574126241178976[0] = state[3];
   out_1121574126241178976[1] = state[4];
   out_1121574126241178976[2] = state[5];
}
void H_13(double *state, double *unused, double *out_1211088533945709272) {
   out_1211088533945709272[0] = 0;
   out_1211088533945709272[1] = 0;
   out_1211088533945709272[2] = 0;
   out_1211088533945709272[3] = 1;
   out_1211088533945709272[4] = 0;
   out_1211088533945709272[5] = 0;
   out_1211088533945709272[6] = 0;
   out_1211088533945709272[7] = 0;
   out_1211088533945709272[8] = 0;
   out_1211088533945709272[9] = 0;
   out_1211088533945709272[10] = 0;
   out_1211088533945709272[11] = 0;
   out_1211088533945709272[12] = 0;
   out_1211088533945709272[13] = 0;
   out_1211088533945709272[14] = 0;
   out_1211088533945709272[15] = 0;
   out_1211088533945709272[16] = 0;
   out_1211088533945709272[17] = 0;
   out_1211088533945709272[18] = 0;
   out_1211088533945709272[19] = 0;
   out_1211088533945709272[20] = 0;
   out_1211088533945709272[21] = 0;
   out_1211088533945709272[22] = 1;
   out_1211088533945709272[23] = 0;
   out_1211088533945709272[24] = 0;
   out_1211088533945709272[25] = 0;
   out_1211088533945709272[26] = 0;
   out_1211088533945709272[27] = 0;
   out_1211088533945709272[28] = 0;
   out_1211088533945709272[29] = 0;
   out_1211088533945709272[30] = 0;
   out_1211088533945709272[31] = 0;
   out_1211088533945709272[32] = 0;
   out_1211088533945709272[33] = 0;
   out_1211088533945709272[34] = 0;
   out_1211088533945709272[35] = 0;
   out_1211088533945709272[36] = 0;
   out_1211088533945709272[37] = 0;
   out_1211088533945709272[38] = 0;
   out_1211088533945709272[39] = 0;
   out_1211088533945709272[40] = 0;
   out_1211088533945709272[41] = 1;
   out_1211088533945709272[42] = 0;
   out_1211088533945709272[43] = 0;
   out_1211088533945709272[44] = 0;
   out_1211088533945709272[45] = 0;
   out_1211088533945709272[46] = 0;
   out_1211088533945709272[47] = 0;
   out_1211088533945709272[48] = 0;
   out_1211088533945709272[49] = 0;
   out_1211088533945709272[50] = 0;
   out_1211088533945709272[51] = 0;
   out_1211088533945709272[52] = 0;
   out_1211088533945709272[53] = 0;
}
void h_14(double *state, double *unused, double *out_5250433830888585960) {
   out_5250433830888585960[0] = state[6];
   out_5250433830888585960[1] = state[7];
   out_5250433830888585960[2] = state[8];
}
void H_14(double *state, double *unused, double *out_460121502938557544) {
   out_460121502938557544[0] = 0;
   out_460121502938557544[1] = 0;
   out_460121502938557544[2] = 0;
   out_460121502938557544[3] = 0;
   out_460121502938557544[4] = 0;
   out_460121502938557544[5] = 0;
   out_460121502938557544[6] = 1;
   out_460121502938557544[7] = 0;
   out_460121502938557544[8] = 0;
   out_460121502938557544[9] = 0;
   out_460121502938557544[10] = 0;
   out_460121502938557544[11] = 0;
   out_460121502938557544[12] = 0;
   out_460121502938557544[13] = 0;
   out_460121502938557544[14] = 0;
   out_460121502938557544[15] = 0;
   out_460121502938557544[16] = 0;
   out_460121502938557544[17] = 0;
   out_460121502938557544[18] = 0;
   out_460121502938557544[19] = 0;
   out_460121502938557544[20] = 0;
   out_460121502938557544[21] = 0;
   out_460121502938557544[22] = 0;
   out_460121502938557544[23] = 0;
   out_460121502938557544[24] = 0;
   out_460121502938557544[25] = 1;
   out_460121502938557544[26] = 0;
   out_460121502938557544[27] = 0;
   out_460121502938557544[28] = 0;
   out_460121502938557544[29] = 0;
   out_460121502938557544[30] = 0;
   out_460121502938557544[31] = 0;
   out_460121502938557544[32] = 0;
   out_460121502938557544[33] = 0;
   out_460121502938557544[34] = 0;
   out_460121502938557544[35] = 0;
   out_460121502938557544[36] = 0;
   out_460121502938557544[37] = 0;
   out_460121502938557544[38] = 0;
   out_460121502938557544[39] = 0;
   out_460121502938557544[40] = 0;
   out_460121502938557544[41] = 0;
   out_460121502938557544[42] = 0;
   out_460121502938557544[43] = 0;
   out_460121502938557544[44] = 1;
   out_460121502938557544[45] = 0;
   out_460121502938557544[46] = 0;
   out_460121502938557544[47] = 0;
   out_460121502938557544[48] = 0;
   out_460121502938557544[49] = 0;
   out_460121502938557544[50] = 0;
   out_460121502938557544[51] = 0;
   out_460121502938557544[52] = 0;
   out_460121502938557544[53] = 0;
}
#include <eigen3/Eigen/Dense>
#include <iostream>

typedef Eigen::Matrix<double, DIM, DIM, Eigen::RowMajor> DDM;
typedef Eigen::Matrix<double, EDIM, EDIM, Eigen::RowMajor> EEM;
typedef Eigen::Matrix<double, DIM, EDIM, Eigen::RowMajor> DEM;

void predict(double *in_x, double *in_P, double *in_Q, double dt) {
  typedef Eigen::Matrix<double, MEDIM, MEDIM, Eigen::RowMajor> RRM;

  double nx[DIM] = {0};
  double in_F[EDIM*EDIM] = {0};

  // functions from sympy
  f_fun(in_x, dt, nx);
  F_fun(in_x, dt, in_F);


  EEM F(in_F);
  EEM P(in_P);
  EEM Q(in_Q);

  RRM F_main = F.topLeftCorner(MEDIM, MEDIM);
  P.topLeftCorner(MEDIM, MEDIM) = (F_main * P.topLeftCorner(MEDIM, MEDIM)) * F_main.transpose();
  P.topRightCorner(MEDIM, EDIM - MEDIM) = F_main * P.topRightCorner(MEDIM, EDIM - MEDIM);
  P.bottomLeftCorner(EDIM - MEDIM, MEDIM) = P.bottomLeftCorner(EDIM - MEDIM, MEDIM) * F_main.transpose();

  P = P + dt*Q;

  // copy out state
  memcpy(in_x, nx, DIM * sizeof(double));
  memcpy(in_P, P.data(), EDIM * EDIM * sizeof(double));
}

// note: extra_args dim only correct when null space projecting
// otherwise 1
template <int ZDIM, int EADIM, bool MAHA_TEST>
void update(double *in_x, double *in_P, Hfun h_fun, Hfun H_fun, Hfun Hea_fun, double *in_z, double *in_R, double *in_ea, double MAHA_THRESHOLD) {
  typedef Eigen::Matrix<double, ZDIM, ZDIM, Eigen::RowMajor> ZZM;
  typedef Eigen::Matrix<double, ZDIM, DIM, Eigen::RowMajor> ZDM;
  typedef Eigen::Matrix<double, Eigen::Dynamic, EDIM, Eigen::RowMajor> XEM;
  //typedef Eigen::Matrix<double, EDIM, ZDIM, Eigen::RowMajor> EZM;
  typedef Eigen::Matrix<double, Eigen::Dynamic, 1> X1M;
  typedef Eigen::Matrix<double, Eigen::Dynamic, Eigen::Dynamic, Eigen::RowMajor> XXM;

  double in_hx[ZDIM] = {0};
  double in_H[ZDIM * DIM] = {0};
  double in_H_mod[EDIM * DIM] = {0};
  double delta_x[EDIM] = {0};
  double x_new[DIM] = {0};


  // state x, P
  Eigen::Matrix<double, ZDIM, 1> z(in_z);
  EEM P(in_P);
  ZZM pre_R(in_R);

  // functions from sympy
  h_fun(in_x, in_ea, in_hx);
  H_fun(in_x, in_ea, in_H);
  ZDM pre_H(in_H);

  // get y (y = z - hx)
  Eigen::Matrix<double, ZDIM, 1> pre_y(in_hx); pre_y = z - pre_y;
  X1M y; XXM H; XXM R;
  if (Hea_fun){
    typedef Eigen::Matrix<double, ZDIM, EADIM, Eigen::RowMajor> ZAM;
    double in_Hea[ZDIM * EADIM] = {0};
    Hea_fun(in_x, in_ea, in_Hea);
    ZAM Hea(in_Hea);
    XXM A = Hea.transpose().fullPivLu().kernel();


    y = A.transpose() * pre_y;
    H = A.transpose() * pre_H;
    R = A.transpose() * pre_R * A;
  } else {
    y = pre_y;
    H = pre_H;
    R = pre_R;
  }
  // get modified H
  H_mod_fun(in_x, in_H_mod);
  DEM H_mod(in_H_mod);
  XEM H_err = H * H_mod;

  // Do mahalobis distance test
  if (MAHA_TEST){
    XXM a = (H_err * P * H_err.transpose() + R).inverse();
    double maha_dist = y.transpose() * a * y;
    if (maha_dist > MAHA_THRESHOLD){
      R = 1.0e16 * R;
    }
  }

  // Outlier resilient weighting
  double weight = 1;//(1.5)/(1 + y.squaredNorm()/R.sum());

  // kalman gains and I_KH
  XXM S = ((H_err * P) * H_err.transpose()) + R/weight;
  XEM KT = S.fullPivLu().solve(H_err * P.transpose());
  //EZM K = KT.transpose(); TODO: WHY DOES THIS NOT COMPILE?
  //EZM K = S.fullPivLu().solve(H_err * P.transpose()).transpose();
  //std::cout << "Here is the matrix rot:\n" << K << std::endl;
  EEM I_KH = Eigen::Matrix<double, EDIM, EDIM>::Identity() - (KT.transpose() * H_err);

  // update state by injecting dx
  Eigen::Matrix<double, EDIM, 1> dx(delta_x);
  dx  = (KT.transpose() * y);
  memcpy(delta_x, dx.data(), EDIM * sizeof(double));
  err_fun(in_x, delta_x, x_new);
  Eigen::Matrix<double, DIM, 1> x(x_new);

  // update cov
  P = ((I_KH * P) * I_KH.transpose()) + ((KT.transpose() * R) * KT);

  // copy out state
  memcpy(in_x, x.data(), DIM * sizeof(double));
  memcpy(in_P, P.data(), EDIM * EDIM * sizeof(double));
  memcpy(in_z, y.data(), y.rows() * sizeof(double));
}




}
extern "C" {

void pose_update_4(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea) {
  update<3, 3, 0>(in_x, in_P, h_4, H_4, NULL, in_z, in_R, in_ea, MAHA_THRESH_4);
}
void pose_update_10(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea) {
  update<3, 3, 0>(in_x, in_P, h_10, H_10, NULL, in_z, in_R, in_ea, MAHA_THRESH_10);
}
void pose_update_13(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea) {
  update<3, 3, 0>(in_x, in_P, h_13, H_13, NULL, in_z, in_R, in_ea, MAHA_THRESH_13);
}
void pose_update_14(double *in_x, double *in_P, double *in_z, double *in_R, double *in_ea) {
  update<3, 3, 0>(in_x, in_P, h_14, H_14, NULL, in_z, in_R, in_ea, MAHA_THRESH_14);
}
void pose_err_fun(double *nom_x, double *delta_x, double *out_6586271605818321114) {
  err_fun(nom_x, delta_x, out_6586271605818321114);
}
void pose_inv_err_fun(double *nom_x, double *true_x, double *out_5462827247733156282) {
  inv_err_fun(nom_x, true_x, out_5462827247733156282);
}
void pose_H_mod_fun(double *state, double *out_2603663633371745212) {
  H_mod_fun(state, out_2603663633371745212);
}
void pose_f_fun(double *state, double dt, double *out_8354595571821016433) {
  f_fun(state,  dt, out_8354595571821016433);
}
void pose_F_fun(double *state, double dt, double *out_8472907892555437029) {
  F_fun(state,  dt, out_8472907892555437029);
}
void pose_h_4(double *state, double *unused, double *out_9170972311010153691) {
  h_4(state, unused, out_9170972311010153691);
}
void pose_H_4(double *state, double *unused, double *out_4423362359278042073) {
  H_4(state, unused, out_4423362359278042073);
}
void pose_h_10(double *state, double *unused, double *out_3888496863401253673) {
  h_10(state, unused, out_3888496863401253673);
}
void pose_H_10(double *state, double *unused, double *out_3538827496373021983) {
  H_10(state, unused, out_3538827496373021983);
}
void pose_h_13(double *state, double *unused, double *out_1121574126241178976) {
  h_13(state, unused, out_1121574126241178976);
}
void pose_H_13(double *state, double *unused, double *out_1211088533945709272) {
  H_13(state, unused, out_1211088533945709272);
}
void pose_h_14(double *state, double *unused, double *out_5250433830888585960) {
  h_14(state, unused, out_5250433830888585960);
}
void pose_H_14(double *state, double *unused, double *out_460121502938557544) {
  H_14(state, unused, out_460121502938557544);
}
void pose_predict(double *in_x, double *in_P, double *in_Q, double dt) {
  predict(in_x, in_P, in_Q, dt);
}
}

const EKF pose = {
  .name = "pose",
  .kinds = { 4, 10, 13, 14 },
  .feature_kinds = {  },
  .f_fun = pose_f_fun,
  .F_fun = pose_F_fun,
  .err_fun = pose_err_fun,
  .inv_err_fun = pose_inv_err_fun,
  .H_mod_fun = pose_H_mod_fun,
  .predict = pose_predict,
  .hs = {
    { 4, pose_h_4 },
    { 10, pose_h_10 },
    { 13, pose_h_13 },
    { 14, pose_h_14 },
  },
  .Hs = {
    { 4, pose_H_4 },
    { 10, pose_H_10 },
    { 13, pose_H_13 },
    { 14, pose_H_14 },
  },
  .updates = {
    { 4, pose_update_4 },
    { 10, pose_update_10 },
    { 13, pose_update_13 },
    { 14, pose_update_14 },
  },
  .Hes = {
  },
  .sets = {
  },
  .extra_routines = {
  },
};

ekf_lib_init(pose)
