import cv2
import time
from ultralytics import YOLO
from gpiozero import AngularServo, DigitalInputDevice
from mfrc522 import SimpleMFRC22
import firebase_admin
from firebase_admin import credentials, firestore

PIN_SERVO = 16

servo = AngularServo(PIN_SERVO, min_angle = -90, max_angle = 90, min_pulse_width = 0.0005)
lector_rfid = SimpleMFRC522()

cred = credentials.Certificate('firebase_key.json')
firebase_admin.initialize_app(cred)
db = firestore.client()

print("Cargando YOLO")
modelo = YOLO('basura_modelo.pt')

def clasificar_imagen(frame):
  resultados = modelo(frame, imgsz = 320, conf = 0.5, verbose = False)
  if len(resultados) > 0 and len(resultados[0].boxes) > 0:
    clase_id = int(resultados[0].boxes.cls[0].item())
    return clase_id
  return None

def asignar_puntos_rfid(timeout = 10.0):
  start_time = time.time()
  while time.time() - start_time < timeout:
    uid, texto = lector_rfid.read_no_block
    if uid:
      doc_ref = db.collection('usuarios').document(str(uid))
      doc_ref.set({
        'puntos': firestore.Increment(1)
        'ultima_actualizacion': firestore.SERVER_TIMESTAMP
      }, merge - True)
      return uid
    time.sleep(0.1)
  return None
def accionar_mecanismo(es_organico):
  if es_organico:
    servo.angle = 90
  else:
    servo.angle = -90
  time.sleep(2)
  servo.angle = 0
  time.sleep(0.5)
def loop_principal():
  cap = cv2.VideoCapture(0, cv2.CAP_V4L2)
  servo.angle = 0

try:
  while True:
    if not sensor_ir.value:
      for _ in range(5):
        cap.read
      ret, frame = cap.read()
      if ret:
        clase_detectada = clasificar_imagen(frame)
        if clase_detectada is not None:
          es_organico = (clase_detectada == 1)
          asignar_puntos_rfid()
          accionar_mecanismo(es_organico)
        else:
          print('No fue posible clasificar')
        time.sleep(0.05)
except KeyboardInterrupt:
  print("Abortando")
finally:
  cap.release()
  servo.detach()
  cv2.destroyAllWindows

if __name__ == "__main__":
  loop_principal()
  
