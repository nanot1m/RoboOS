#pragma once
#include "Behavior.h"
// Local clock phase, expression, attention and motion level arrive together.
struct Character {
 int day=0,feeling=0,attention=0,motion=0;
 uint32_t changed=0,received=0;
 void read(int code,uint32_t now){
  if(code<0||code>3522||code/100%10>5||code/10%10>2||code%10>2)return;
  day=code/1000;feeling=code/100%10;
  int next=code/10%10;
  if(next!=attention)changed=now;
  attention=next;motion=code%10;received=now;
 }
 bool thinking(uint32_t now) const {return attention==1 && now-received<3500;}
 int lift(uint32_t now) const {
  uint32_t t=now-changed;
  if(!motion||!thinking(now)||t<260||t>=1300)return 0;
  return motion==1?23:38;
 }
 Pose style(int face,uint32_t now) const {
  Pose result=pose(face);
  if(face==Speak&&feeling){
   result=pose(feeling);
   if(feeling==Happy||feeling==Love)result.height+=8;
   if(feeling==Sad)result.tilt=-.18f;
  }else if(face==Idle){
   // Morning, daytime, evening, night.
   const Pose idle[]={{53,82,0,0,109,245,206},pose(Idle),
                      {53,68,0,0,246,178,132},{53,50,0,0,126,133,210}};
   result=idle[day];
   if(feeling){
    Pose tint=pose(feeling);
    result.r=(result.r+tint.r)/2;result.g=(result.g+tint.g)/2;result.b=(result.b+tint.b)/2;
   }
  }
  return result;
 }
};
