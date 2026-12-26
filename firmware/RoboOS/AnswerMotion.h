#pragma once
#include "Tracking.h"

// Sign selects the axis. Magnitude 1 is gentle, 2 is full.
// The servo library interpolates each target with a critically damped spring.
struct AnswerMotion {
 int kind=0,baseYaw=0,basePitch=0;
 uint32_t since=0;
 void start(int sign,int yaw,int pitch,uint32_t now){
  kind=sign;since=now;
  baseYaw=Tracking::limit(yaw,-500,500);
  basePitch=Tracking::limit(pitch,80,750);
 }
 int speed()const{return kind==1||kind==-1?360:440;}
 void target(uint32_t now,int &yaw,int &pitch){
  uint32_t dt=now-since;
  yaw=baseYaw;pitch=basePitch;
  if(kind>0 && dt<320){
   int dip=kind==1?65:105;
   pitch+=basePitch>=80+dip?-dip:dip;
  }else if(kind<0 && dt<700){
   int span=kind==-1?40:70;
   int side=baseYaw>0?-span:span;
   yaw=Tracking::limit(baseYaw+(dt<300?side:-side),-500,500);
  }else if(dt>=(kind>0?680:1080))kind=0;
 }
};
