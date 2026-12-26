#include "../firmware/RoboOS/Networks.h"
#include <cassert>
int main(){
 Networks n;
 assert(n.choose(0,0)==-1);
 assert(n.save("home","12345678","10.0.0.1"));
 assert(n.save("desk","12345678","10.1.0.1"));
 assert(n.choose(2,0)==1 && n.choose(3,0)==0);
 assert(n.choose(3,1)==1 && n.choose(3,3)==-1);
 assert(n.choose(0,1)==1);
 assert(n.save("home","abcdefgh","10.0.0.2") && n.size()==2);
 assert(!strcmp(n.items[0].host,"10.0.0.2") && !strcmp(n.items[0].key,"abcdefgh"));
 for(char c='a';c<'g';++c){
  char name[]={c,0};
  assert(n.save(name,"12345678","10.0.0.1"));
 }
 assert(!n.save("overflow","12345678","10.0.0.1"));
 assert(n.size()==8 && n.find("desk")==7);
 assert(n.save("desk","newpassword","10.0.1.1") && n.find("desk")==0);
 assert(n.erase("desk") && n.find("desk")==-1 && n.size()==7);
 assert(!n.erase("not found"));
}
