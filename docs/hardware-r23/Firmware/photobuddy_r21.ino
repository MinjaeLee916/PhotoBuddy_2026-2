/* R21.4 firmware, used unchanged by hardware package R22 (printed bushings only).
 * Classic ESP32 WROOM only. Candidate servo calibration, not a drop arrest.
 * No ESP32Servo allocation: servo LEDC group0 ch0..3, motors group1 ch8..11.
 * Firmware core target: esp32:esp32 3.0.7. Host simulation is not hardware proof.
 *
 * R21.4 has NO switches. Lift travel is ended mechanically by printed stops
 * (rack lugs UM05 vs carriage tab UM06 at q=-3 and q=203 mm). The lock pin is
 * confirmed by a fixed settle time, not by sensing: OK_LOCK / OK_UNLOCK mean
 * "commanded and waited LOCK_SETTLE_MS", never "pin seen in hole".
 * R22 has no lock return spring: power off only after STATUS LOCK=1 OP=0.
 * EN21 must not be hardwired HIGH.
 */
#include <Arduino.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
const int MOTOR_PINS[]={16,17,18,19};
const int SERVO_PINS[]={13,14,26,27}; // lift, lock, pan, tilt
const int PIN_EN=21;
// Lift: q (mm) -> servo deg = LIFT_DEG_AT_Q0 + LIFT_DIR*q/MM_PER_RAD (rad->deg).
// Calibrate on the bench: q=0 -> 10.0, q=100 -> 81.6, q=200 -> 153.2 (LIFT_DIR=+1).
// If the carriage moves DOWN as the angle increases, set LIFT_DIR=-1 and
// LIFT_DEG_AT_Q0 to about 170 (then q=200 -> 26.8).
constexpr float MM_PER_RAD=80.0f, LIFT_DEG_AT_Q0=10.0f, LIFT_DIR=1.0f;
constexpr float Q_MAX=200.0f, Q_PITCH=25.0f;
// Lock scotch yoke (crank 5.5 mm, pin engagement 8 mm): needs ~180 deg swing.
// LOCK_DEG = finger toward the backbone (+y, pin in hole).
const float LOCK_DEG=10.0f, FREE_DEG=170.0f;
// REFERENCE must not jump a lift servo that is already holding a position.
const float REF_MATCH_DEG=0.5f;
const unsigned long LOCK_SETTLE_MS=1000, DRIVE_LEASE=300, MOTION_TIMEOUT=2000;
static_assert(LIFT_DIR==1.0f||LIFT_DIR==-1.0f,"LIFT_DIR must be +1 or -1");
static_assert(LIFT_DEG_AT_Q0>=0.0f && LIFT_DEG_AT_Q0<=180.0f,"lift zero out of servo range");
static_assert(LIFT_DEG_AT_Q0+LIFT_DIR*Q_MAX/MM_PER_RAD*57.29578f>=0.0f &&
              LIFT_DEG_AT_Q0+LIFT_DIR*Q_MAX/MM_PER_RAD*57.29578f<=180.0f,"lift stroke out of servo range");
enum LockState{LOCK_UNKNOWN=0,LOCK_ENGAGED=1,LOCK_FREE=2};
bool pwmReady=false, referenced=false, stopped=false, enabled=false;
bool liftDriven=false; // lift servo is receiving pulses (holding liftDeg)
float liftDeg=LIFT_DEG_AT_Q0, zEstimate=0, pan=0, tilt=0, targetZ=0;
int lockState=LOCK_UNKNOWN;
int op=0; // 0 idle, 1 unlock, 2 lock, 3 lift, 4 reference settle
unsigned long opAt=0, lastStep=0, lastDrive=0;
char rx[80];size_t used=0;bool overflow=false;
float liftAngle(float q){return LIFT_DEG_AT_Q0+LIFT_DIR*q/MM_PER_RAD*180.0f/PI;}
void duty(int pin,int channel,int value){
#if ESP_ARDUINO_VERSION_MAJOR >= 3
 ledcWrite(pin,value);
#else
 ledcWrite(channel,value);
#endif
}
void servoAngle(int index,float angle){
 // Calibrate actual linkage before enabling; candidate 500..2500us over 180deg.
 float us=500.0f+constrain(angle,0.0f,180.0f)*2000.0f/180.0f;
 duty(SERVO_PINS[index],index,(int)roundf(us/20000.0f*65535.0f));
}
void zeroDrive(){
 digitalWrite(PIN_EN,LOW);enabled=false;
 for(int i=0;i<4;i++)duty(MOTOR_PINS[i],8+i,0);
}
void halt(){
 zeroDrive();stopped=true;referenced=false;
 if(op){
  if(op!=3)lockState=LOCK_UNKNOWN; // interrupted pin move: position unknown
  op=0;Serial.println("ERR_ABORTED");
 }
 // Keep last servo pulse (holding torque); never claim this prevents a fall.
}
bool numeric(const char* text,float &a){
 char *end; a=strtof(text,&end);
 return end!=text && *end=='\0' && isfinite(a);
}
bool slot(float a){return a>=0 && a<=Q_MAX && fabsf(a/Q_PITCH-roundf(a/Q_PITCH))<=.001f;}
void handleLine(const char* line){
 if(!strcmp(line,"STOP")){halt();Serial.println("OK_STOP");return;}
 if(!strcmp(line,"STATUS")){
  Serial.printf("STATUS PAN=%.1f TILT=%.1f Z_EST=%.1f EN=%d REF=%d STOP=%d OP=%d LOCK=%d\n",pan,tilt,zEstimate,enabled,referenced,stopped,op,lockState);return;
 }
 if(!pwmReady){halt();Serial.println("ERR_HARDWARE");return;}
 if(op){Serial.println("ERR_BUSY");return;}
 float a;
 // REFERENCE <q>: operator has seated the lock pin by hand in the hole for slot q.
 if(!strncmp(line,"REFERENCE",9) && (line[9]=='\0'||line[9]==' ')){
  if(line[9]!=' '||!numeric(line+10,a)||!slot(a)){Serial.println("ERR_REFERENCE_ARGS");return;}
  // Once the lift servo holds an angle, only the slot it is already at may be
  // referenced: no unramped jump. Otherwise reset the board (servos go limp),
  // seat the pin by hand, then REFERENCE.
  if(liftDriven && fabsf(liftAngle(a)-liftDeg)>REF_MATCH_DEG){Serial.println("ERR_REFERENCE_MISMATCH");return;}
  zeroDrive();zEstimate=a;targetZ=a;liftDeg=liftAngle(a);
  servoAngle(0,liftDeg);liftDriven=true;servoAngle(1,LOCK_DEG);lockState=LOCK_UNKNOWN;
  stopped=false;referenced=false;op=4;opAt=millis();return;
 }
 if(stopped){Serial.println("ERR_STOPPED");return;}
 if(!strcmp(line,"LOCK")||!strcmp(line,"UNLOCK")){
  if(!referenced || enabled){Serial.println("ERR_INTERLOCK");return;}
  op=!strcmp(line,"UNLOCK")?1:2;opAt=millis();lockState=LOCK_UNKNOWN;
  servoAngle(1,op==1?FREE_DEG:LOCK_DEG);return;
 }
 if(!strncmp(line,"DRIVE ",6)){
  int l,r,n=0;
  if(sscanf(line+6,"%d %d%n",&l,&r,&n)!=2 || line[6+n]!='\0' || abs(l)>80 || abs(r)>80){Serial.println("ERR_DRIVE_ARGS");return;}
  if(!referenced||lockState!=LOCK_ENGAGED){zeroDrive();Serial.println("ERR_LOCK_REQUIRED");return;}
  zeroDrive(); // break before make on direction reversal
  duty(16,8,l>0?l:0);duty(17,9,l<0?-l:0);duty(18,10,r>0?r:0);duty(19,11,r<0?-r:0);
  enabled=l||r;digitalWrite(PIN_EN,enabled?HIGH:LOW);lastDrive=millis();Serial.println("OK_DRIVE");return;
 }
 if(!strncmp(line,"Z ",2)){
  if(!numeric(line+2,a)||!slot(a)){Serial.println("ERR_Z_ARGS");return;}
  if(!referenced||lockState!=LOCK_FREE||enabled){Serial.println("ERR_INTERLOCK");return;}
  targetZ=a;op=3;opAt=millis();lastStep=opAt;return;
 }
 if(!strncmp(line,"PAN ",4)||!strncmp(line,"TILT ",5)){
  bool p=line[0]=='P';int off=p?4:5;
  if(!numeric(line+off,a)||a<(p?-45:-20)||a>(p?45:30)||enabled){Serial.println("ERR_ANGLE_ARGS");return;}
  if(p){pan=a;servoAngle(2,90+a);Serial.println("OK_PAN");}
  else{tilt=a;servoAngle(3,90+a);Serial.println("OK_TILT");}return;
 }
 Serial.println("ERR_UNKNOWN");
}
void service(){
 unsigned long now=millis();
 if(enabled && (now-lastDrive>=DRIVE_LEASE || lockState!=LOCK_ENGAGED))zeroDrive();
 if(!op)return;
 if(now-opAt>MOTION_TIMEOUT){halt();return;}
 if(op==1||op==2||op==4){
  // Timed confirmation only: no sensor. Settle time covers ~180 deg at MG996R speed.
  if(now-opAt>=LOCK_SETTLE_MS){
   lockState=op==1?LOCK_FREE:LOCK_ENGAGED;
   if(op==4){referenced=true;Serial.println("OK_REFERENCE");}
   else Serial.println(op==1?"OK_UNLOCK":"OK_LOCK");
   op=0;
  }
  return;
 }
 if(lockState!=LOCK_FREE){halt();return;}
 float target=liftAngle(targetZ);
 if(now-lastStep>=15){
  lastStep=now;float difference=target-liftDeg;
  if(fabsf(difference)<=.2f){liftDeg=target;servoAngle(0,liftDeg);zEstimate=targetZ;op=0;Serial.println("OK_Z");return;}
  liftDeg+=constrain(difference,-2.0f,2.0f);servoAngle(0,liftDeg);
 }
}
void setup(){
 Serial.begin(115200);pinMode(PIN_EN,OUTPUT);digitalWrite(PIN_EN,LOW);
 pwmReady=true;
 for(int i=0;i<4;i++){
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  pwmReady=ledcAttachChannel(SERVO_PINS[i],50,16,i)&&pwmReady;
  pwmReady=ledcAttachChannel(MOTOR_PINS[i],1000,8,8+i)&&pwmReady;
#else
  pwmReady=(ledcSetup(i,50,16)>0)&&pwmReady;ledcAttachPin(SERVO_PINS[i],i);
  pwmReady=(ledcSetup(8+i,1000,8)>0)&&pwmReady;ledcAttachPin(MOTOR_PINS[i],8+i);
#endif
 }
 zeroDrive(); // No boot lift/lock jump. REFERENCE <q> after seating the pin by hand.
 for(int i=0;i<4;i++)duty(SERVO_PINS[i],i,0);
 Serial.println("READY_R21_4");
}
void loop(){
 service();
 // Bounded parser avoids readStringUntil blocking watchdog/STOP.
 for(int budget=0;budget<80 && Serial.available();budget++){
  char c=(char)Serial.read();
  if(c=='\r')continue;
  if(c=='\n'){
   rx[used]='\0';if(overflow){halt();Serial.println("ERR_LINE_LENGTH");}else if(used)handleLine(rx);
   used=0;overflow=false;
  }else if(used<sizeof(rx)-1)rx[used++]=c;else overflow=true;
  service();
 }
}
