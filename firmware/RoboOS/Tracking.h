#pragma once
struct Tracking {
 static int limit(int x,int lo,int hi){return x<lo?lo:x>hi?hi:x;}
 // The screen faces the viewer. Mirror the camera X coordinate once.
 static int gaze(int x){return limit(-x/2,-38,38);}
 static int yaw(int prev,int x){
  int delta=(x>9||x< -9)?limit(x*11/10,-85,85):0;
  return limit(prev+delta,-500,500);
 }
 static int pitch(int prev,int y){
  int delta=(y>9||y< -9)?limit(y*4/5,-60,60):0;
  return limit(prev-delta,80,750);
 }
};
