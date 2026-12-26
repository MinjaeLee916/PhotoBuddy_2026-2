#include "arduino_stub/Arduino.h"
#include <cassert>
unsigned long clockMs=0;int pins[40],duties[40];SerialStub Serial;
#include "../esp32_firmware/photobuddy_r21/photobuddy_r21.ino"
void line(const char*s){Serial.in=std::string(s)+"\n";loop();}
void wait(unsigned long ms){for(unsigned long t=0;t<ms;t+=5){clockMs+=5;loop();}}
// Core 3 writes by pin, core 2 by LEDC channel (servo index).
int usToDeg(int pin){int i=pin==13?0:pin==14?1:pin==26?2:3;int d=ESP_ARDUINO_VERSION_MAJOR>=3?duties[pin]:duties[i];
 return (int)lroundf((d/65535.0f*20000.0f-500.0f)*180.0f/2000.0f);}
const std::string& last(){return Serial.out.back();}
// Board reset (EN button / power cycle): globals back to boot values, servos limp.
void reboot(){
 pwmReady=false;referenced=false;stopped=false;enabled=false;liftDriven=false;
 liftDeg=LIFT_DEG_AT_Q0;zEstimate=0;targetZ=0;lockState=LOCK_UNKNOWN;op=0;used=0;overflow=false;
 std::fill(duties,duties+40,0);setup();assert(last()=="READY_R21_4");
}
int main(){
 std::fill(pins,pins+40,HIGH);setup();assert(pins[21]==LOW);assert(last()=="READY_R21_4");
 // Nothing moves before REFERENCE <q>.
 line("Z 100");assert(last()=="ERR_INTERLOCK");
 line("UNLOCK");assert(last()=="ERR_INTERLOCK");
 line("DRIVE 10 10");assert(last()=="ERR_LOCK_REQUIRED" && !enabled);
 line("REFERENCE");assert(last()=="ERR_REFERENCE_ARGS");
 line("REFERENCE 26");assert(last()=="ERR_REFERENCE_ARGS");
 line("REFERENCE 225");assert(last()=="ERR_REFERENCE_ARGS");
 line("REFERENCEX 0");assert(last()=="ERR_UNKNOWN");
 // REFERENCE 100: lift held at 81.6 deg, lock driven to LOCK_DEG, OK only after settle.
 line("REFERENCE 100");assert(op==4 && !referenced);
 assert(usToDeg(13)==82 && usToDeg(14)==10);
 line("Z 125");assert(last()=="ERR_BUSY");
 wait(990);assert(op==4);wait(20);assert(referenced && op==0 && lockState==LOCK_ENGAGED && last()=="OK_REFERENCE");
 assert(zEstimate==100.0f);
 // Drive only while locked; lease still expires.
 line("DRIVE 70 70");assert(enabled);clockMs+=301;loop();assert(!enabled && pins[21]==LOW);
 line("DRIVE 81 0");assert(last()=="ERR_DRIVE_ARGS");
 // Z refused while locked.
 line("Z 125");assert(last()=="ERR_INTERLOCK");
 // UNLOCK is timed: lock servo to FREE_DEG, no OK before LOCK_SETTLE_MS.
 line("UNLOCK");assert(op==1 && usToDeg(14)==170 && lockState==LOCK_UNKNOWN);
 wait(500);assert(op==1);wait(510);assert(op==0 && lockState==LOCK_FREE && last()=="OK_UNLOCK");
 line("DRIVE 10 10");assert(last()=="ERR_LOCK_REQUIRED" && !enabled);
 line("Z nan");assert(last()=="ERR_Z_ARGS");
 line("Z 26");assert(last()=="ERR_Z_ARGS");
 line("Z 201");assert(last()=="ERR_Z_ARGS");
 // Full stroke: q=200 -> 153.2 deg, q=0 -> 10 deg, rate-limited.
 line("Z 200");assert(op==3);wait(1200);assert(op==0 && last()=="OK_Z" && zEstimate==200.0f && usToDeg(13)==153);
 line("Z 0");wait(1200);assert(last()=="OK_Z" && usToDeg(13)==10);
 line("LOCK");wait(1010);assert(last()=="OK_LOCK" && lockState==LOCK_ENGAGED && usToDeg(14)==10);
 // STATUS has no limit-switch field anymore.
 line("STATUS");assert(last().rfind("STATUS ",0)==0 && last().find("LIM=")==std::string::npos && last().find("LOCK=1")!=std::string::npos);
 // STOP mid-lift: halt, reference lost, ERR_STOPPED until REFERENCE.
 line("UNLOCK");wait(1010);line("Z 100");assert(op==3);clockMs+=16;loop();
 line("STOP");assert(!op && stopped && !referenced && !enabled);
 line("Z 100");assert(last()=="ERR_STOPPED");
 line("LOCK");assert(last()=="ERR_STOPPED");
 // Carriage stopped between slots while the lift servo holds 12 deg:
 // REFERENCE to any slot would jump the servo, so it is refused, nothing moves.
 {int liftBefore=duties[ESP_ARDUINO_VERSION_MAJOR>=3?13:0],lockBefore=duties[ESP_ARDUINO_VERSION_MAJOR>=3?14:1];
  for(const char*q:{"REFERENCE 0","REFERENCE 25","REFERENCE 200"}){
   line(q);assert(last()=="ERR_REFERENCE_MISMATCH" && op==0 && stopped && !referenced);
   assert(duties[ESP_ARDUINO_VERSION_MAJOR>=3?13:0]==liftBefore && duties[ESP_ARDUINO_VERSION_MAJOR>=3?14:1]==lockBefore);
  }}
 // Recovery: reset the board (servos limp), seat the pin by hand, REFERENCE.
 reboot();line("REFERENCE 25");wait(1010);assert(referenced && !stopped && usToDeg(13)==28);
 // Re-referencing the slot the servo already holds is allowed (e.g. after STOP while parked).
 line("STOP");line("REFERENCE 25");assert(op==4);wait(1010);assert(referenced && last()=="OK_REFERENCE");
 // Parked and referenced at 25: a different slot is still a jump, refused.
 line("REFERENCE 200");assert(last()=="ERR_REFERENCE_MISMATCH" && referenced && zEstimate==25.0f);
 // STOP during a pin move leaves the lock state unknown.
 line("UNLOCK");wait(300);line("STOP");assert(lockState==LOCK_UNKNOWN && !referenced);
 // Lock state lost mid-lift (defensive) -> halt.
 line("REFERENCE 25");wait(1010);line("UNLOCK");wait(1010);line("Z 50");lockState=LOCK_ENGAGED;clockMs+=16;loop();assert(stopped && !op);
 // Overflow halts.
 reboot();line("REFERENCE 0");wait(1010);assert(referenced);
 Serial.in=std::string(100,'X')+"\n";loop();loop();assert(stopped);
 puts("Firmware host checks passed: reference<q>, no-jump reference, timed lock, lease, interlocks, STOP, args, overflow");
}
