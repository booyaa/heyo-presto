import os as uos
from wavePlayer import wavePlayer
player = wavePlayer()

try:
    while True:
        # repeat this over and over until the keyboard shuts down the circuit
        player.play('r2d2-cheerful.wav')
except KeyboardInterrupt:
    player.stop()
    print("wave player terminated")