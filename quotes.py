# a small python script to post random quotes to a server
import random
import urllib.request
import urllib.parse
from time import sleep

# cSpell:disable
quotes = [
        "fuck it, dude. let's go bowling",
        "fist my bump.",
        "leeloo multipass",
        "grumpy. angry. stupid. how long since last sleep, question?",
        "shut the fuck up donny",
        "good. proud. i am scary space monster. you are leaky space blob.",
        "amaze. amaze. amaze.",
        "words of *great* encouragement!",
        "grace rocky save stars",
        "aragorn: gentlemen, we do not stop 'til nightfall. pippin: what about breakfast?",
        "one does not simply walk into mordor.",
        "i don't know half of you half as well as i should like, and i like less than half of you half as well as you deserve.",
        "fly, you fools!",
        "fool of a took!",
        "keep it secret. keep it safe.",
        "you shall not pass!",
        "ash nazg durbatuluk, ash nazg gimbatul, ash nazg thrakatuluk, agh burzum-ishi krimpatul.",
        "my precious.",
        "precioussss.",
        "gollum, gollum.",
        "we wants it, we needs it. must have the precious.",
        "he's a baggins, not some blockheaded bracegirdle from hardbottle.",
        "it's a dangerous business, frodo, going out your door.",
        "they're taking the hobbits to isengard"
]
server_ip = "192.168.1.250"
sleep_in_seconds = 300

def post_message(message):
    data = urllib.parse.urlencode({"text": message}).encode()
    req = urllib.request.Request(f"http://{server_ip}/", data=data, method="POST")
    with urllib.request.urlopen(req) as resp:
        if resp.status == 200:
            print(f"Message sent successfully: {message}")
        else:
            raise Exception(f"Error: {resp.status} {resp.reason}")

while True:
    message = random.choice(quotes)
    post_message(message)
    print(f"Sleeping for 300 seconds after sending message: {message}")
    sleep(sleep_in_seconds)

