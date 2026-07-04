#include <LiquidCrystal.h>

/**
 * Pothole Detection and Driver Alert System
 * Firmware for NodeMCU ESP8266
 * 
 * Target hardware: NodeMCU 1.0 (ESP-12E Module)
 * Sensors: HC-SR04 Ultrasonic sensor, 16x2 Parallel LCD, Piezo Buzzer
 */

// LCD Pin configuration (NodeMCU mapping)
const int rs = D1; // Register Select -> D1 (GPIO5)
const int en = D2; // Enable pin      -> D2 (GPIO4)
const int d4 = D3; // Data bus pin 4  -> D3 (GPIO0)
const int d5 = D4; // Data bus pin 5  -> D4 (GPIO2)
const int d6 = D7; // Data bus pin 6  -> D7 (GPIO13)
const int d7 = D0; // Data bus pin 7  -> D0 (GPIO16)

// Ultrasonic Sensor Pins
const int trigPin = D5; // trigger output -> D5 (GPIO14)
const int echoPin = D6; // echo input      -> D6 (GPIO12)

// Buzzer Pin
const int buzzerPin = D8; // positive terminal -> D8 (GPIO15)

// Initialize LiquidCrystal library with defined pin interface
LiquidCrystal lcd(rs, en, d4, d5, d6, d7);

// Distance configuration variables
const int normalDistance = 70; // Reference height of flat road in cm
unsigned long lastSensorReadTime = 0;
const unsigned long sensorReadInterval = 150; // Period between measurements in milliseconds

// Buzzer timing variables (non-blocking)
unsigned long lastBuzzerToggleTime = 0;
bool buzzerState = false;
int beepOnTime = 0;
int beepOffTime = 0;

// State Enumerations for Alert Severity
enum AlertState {
  ALERT_NORMAL,
  ALERT_SMALL,
  ALERT_MEDIUM,
  ALERT_BIG
};

AlertState currentState = ALERT_NORMAL;
int currentDistance = 70;
int difference = 0;

void setup() {
  // Initialize Serial port for monitoring and Python visualization link
  Serial.begin(115200);
  
  // Set Pin Modes
  pinMode(trigPin, OUTPUT);
  pinMode(echoPin, INPUT);
  pinMode(buzzerPin, OUTPUT);
  digitalWrite(buzzerPin, LOW); // Initially OFF

  // Initialize LCD display
  lcd.begin(16, 2);
  lcd.clear();
  lcd.print("Pothole System");
  lcd.setCursor(0, 1);
  lcd.print("Starting Up...");
  
  // Status check output
  Serial.println("\n[SYSTEM] Pothole Alert System Initialized.");
  delay(1500);
  lcd.clear();
}

void loop() {
  unsigned long currentMillis = millis();

  // Read Ultrasonic distance periodically (non-blocking)
  if (currentMillis - lastSensorReadTime >= sensorReadInterval) {
    lastSensorReadTime = currentMillis;
    readUltrasonicSensor();
    evaluatePotholeState();
    updateDisplay();
  }

  // Toggle Buzzer alerts based on severity
  handleBuzzer(currentMillis);
}

/**
 * Triggers the HC-SR04 ultrasonic sensor and reads pulse length
 */
void readUltrasonicSensor() {
  digitalWrite(trigPin, LOW);
  delayMicroseconds(2);
  
  digitalWrite(trigPin, HIGH);
  delayMicroseconds(10);
  digitalWrite(trigPin, LOW);
  
  // Read high pulse length with 30ms timeout (max distance approx 5 meters)
  long duration = pulseIn(echoPin, HIGH, 30000);
  
  // Check for timeout / read errors
  if (duration == 0) {
    currentDistance = normalDistance;
  } else {
    // Distance speed of sound = 340m/s or 0.034 cm/us (divided by 2 for round-trip)
    currentDistance = duration * 0.034 / 2;
  }
}

/**
 * Compares current distance to baseline and evaluates pothole severity
 */
void evaluatePotholeState() {
  // Calculate difference
  difference = currentDistance - normalDistance;
  
  // Ignore negative difference (representing vehicle bumps)
  if (difference < 0) {
    difference = 0;
  }

  // Map differences to alert categories and sound frequencies
  if (difference <= 5) {
    currentState = ALERT_NORMAL;
    beepOnTime = 0;
    beepOffTime = 0; // Constant OFF
  } 
  else if (difference > 5 && difference <= 7) {
    currentState = ALERT_SMALL;
    beepOnTime = 200; 
    beepOffTime = 800; // Slow beep (1000ms interval)
  } 
  else if (difference > 7 && difference <= 10) {
    currentState = ALERT_MEDIUM;
    beepOnTime = 150; 
    beepOffTime = 350; // Medium beep (500ms interval)
  } 
  else { // difference > 10
    currentState = ALERT_BIG;
    beepOnTime = 100;
    beepOffTime = 100; // Fast emergency beep (200ms interval)
  }
}

/**
 * Updates LCD visual contents only on status changes to prevent LCD flashing
 */
void updateDisplay() {
  static AlertState lastState = (AlertState)-1;
  static int lastDiff = -999;
  
  if (currentState != lastState || difference != lastDiff) {
    lastState = currentState;
    lastDiff = difference;
    
    lcd.clear();
    
    // Top Row: Severity Info
    lcd.setCursor(0, 0);
    switch (currentState) {
      case ALERT_NORMAL:
        lcd.print("Normal Road");
        break;
      case ALERT_SMALL:
        lcd.print("Small Pothole");
        break;
      case ALERT_MEDIUM:
        lcd.print("Medium Pothole");
        break;
      case ALERT_BIG:
        lcd.print("BIG POTHOLE!");
        break;
    }
    
    // Bottom Row: Distance Values
    lcd.setCursor(0, 1);
    lcd.print("D: ");
    lcd.print(currentDistance);
    lcd.print("cm Diff:+");
    lcd.print(difference);
    lcd.print("cm");
    
    // Write out metrics to Serial for Python logging integration
    Serial.print("INFO: ");
    Serial.print("State=");
    Serial.print(currentState == ALERT_NORMAL ? "Normal" : (currentState == ALERT_SMALL ? "Small" : (currentState == ALERT_MEDIUM ? "Medium" : "BIG")));
    Serial.print(", Distance=");
    Serial.print(currentDistance);
    Serial.print("cm, Diff=+");
    Serial.print(difference);
    Serial.println("cm");
  }
}

/**
 * Drives the Piezo Buzzer using non-blocking millis scheduler
 */
void handleBuzzer(unsigned long currentMillis) {
  if (beepOnTime == 0 && beepOffTime == 0) {
    digitalWrite(buzzerPin, LOW);
    buzzerState = false;
    return;
  }

  int cyclePeriod = beepOnTime + beepOffTime;
  unsigned long timeInCycle = (currentMillis - lastBuzzerToggleTime) % cyclePeriod;

  if (timeInCycle < beepOnTime) {
    if (!buzzerState) {
      digitalWrite(buzzerPin, HIGH);
      buzzerState = true;
    }
  } else {
    if (buzzerState) {
      digitalWrite(buzzerPin, LOW);
      buzzerState = false;
    }
  }
}
