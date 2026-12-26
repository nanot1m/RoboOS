#pragma once
#include <stdint.h>
struct IMA {
 int value=0,index=0;
 int step() const {
  static const int table[]={7,8,9,10,11,12,13,14,16,17,19,21,23,25,28,31,34,37,41,45,50,55,60,66,73,80,88,97,107,118,130,143,157,173,190,209,230,253,279,307,337,371,408,449,494,544,598,658,724,796,876,963,1060,1166,1282,1411,1552,1707,1878,2066,2272,2499,2749,3024,3327,3660,4026,4428,4871,5358,5894,6484,7132,7845,8630,9493,10442,11487,12635,13899,15289,16818,18500,20350,22385,24623,27086,29794,32767};
  return table[index];
 }
 int16_t decode(int code){
  static const int changes[]={-1,-1,-1,-1,2,4,6,8};
  int s=step(),delta=(s>>3)+((code&4)?s:0)+((code&2)?(s>>1):0)+((code&1)?(s>>2):0);
  value+=(code&8)?-delta:delta;
  if(value>32767)value=32767;
  if(value< -32768)value=-32768;
  index+=changes[code&7];
  if(index<0)index=0;
  if(index>88)index=88;
  return value;
 }
 int encode(int16_t input){
  int d=int(input)-value,s=step(),code=0;
  if(d<0){code=8;d=-d;}
  if(d>=s){code|=4;d-=s;}
  s>>=1;if(d>=s){code|=2;d-=s;}
  s>>=1;if(d>=s)code|=1;
  decode(code);return code;
 }
};
