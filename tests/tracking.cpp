#include "../firmware/RoboOS/Tracking.h"
#include <cassert>
int main(){
 for(int x=-100;x<=100;x++){
  assert(Tracking::gaze(x)==-Tracking::gaze(-x));
  assert(Tracking::yaw(0,x)==-Tracking::yaw(0,-x));
  if(x>9||x< -9)assert(Tracking::gaze(x)*Tracking::yaw(0,x)<0);
  int yaw=0,pitch=250;
  for(int n=0;n<100;n++){
   yaw=Tracking::yaw(yaw,x);pitch=Tracking::pitch(pitch,x);
   assert(yaw>=-500&&yaw<=500&&pitch>=80&&pitch<=750);
  }
 }
 assert(Tracking::pitch(730,-60)==750);assert(Tracking::pitch(110,80)==80);
 assert(Tracking::pitch(410,-50)>410);assert(Tracking::pitch(140,50)<140);
 assert(Tracking::yaw(17,8)==17);
 assert(Tracking::pitch(730,-60)==750);assert(Tracking::pitch(110,80)==80);
 assert(Tracking::pitch(410,-50)>410);assert(Tracking::pitch(140,50)<140);
 assert(Tracking::yaw(170,60)>200);
}
