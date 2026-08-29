import socket
import threading
import time
import os
import tomli


from .reader import BotPacketReader
from .packets import (
    create_packet,
    write_varint,
    write_string
)


BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

CONFIG_PATH = os.path.join(
    BASE_DIR,
    "bot_config.toml"
)


with open(
    CONFIG_PATH,
    "rb"
) as config_file:

    CONFIG = tomli.load(
        config_file
    )


HOST = CONFIG["java"]["host"]
PORT = CONFIG["java"]["port"]
PROTOCOL = CONFIG["java"]["protocol"]

stop_event = threading.Event()


state = "HANDSHAKE"

packet_count = 0
start_time = None


def send(sock, packet_id, payload=b""):

    sock.send(
        create_packet(
            packet_id,
            payload
        )
    )


def set_state(new_state):

    global state

    state = new_state

    print(
        f"[Bot] State -> {state}"
    )


def receive_loop(sock):

    global packet_count

    reader = BotPacketReader(sock)

    try:

        while not stop_event.is_set():

            packet = reader.read_packet()

            packet_count += 1

            packet_id = packet["id"]

            print()
            print(
                "========== SERVER PACKET =========="
            )

            print(
                "Length:",
                packet["length"]
            )

            print(
                "ID:",
                packet_id
            )

            print(
                "State:",
                state
            )

            print(
                "HEX:"
            )

            print(
                packet["data"].hex()
            )

            print()

            handle_server_packet(
                sock,
                packet
            )

            print(
                "==================================="
            )

            print(
                "> ",
                end="",
                flush=True
            )


    except Exception as e:

        if not stop_event.is_set():

            print()
            print(
                "Receiver stopped:"
            )

            print(
                e
            )


def handle_server_packet(sock, packet):

    packet_id = packet["id"]


    if state == "LOGIN":

        handle_login_packet(
            sock,
            packet
        )

        return


    if state == "CONFIGURATION":

        handle_configuration_packet(
            sock,
            packet
        )

        return


    if state == "PLAY":

        handle_play_packet(
            packet
        )


def handle_login_packet(sock, packet):

    packet_id = packet["id"]


    if packet_id == 2:

        print(
            "[Bot] Detected Login Success"
        )

        print(
            "[Bot] Sending Login Acknowledged"
        )

        login_acknowledged(
            sock
        )

        set_state(
            "CONFIGURATION"
        )


    else:

        print(
            "[Bot] Login packet:",
            packet_id
        )


def handle_configuration_packet(sock, packet):

    packet_id = packet["id"]


    print(
        "[Bot] Configuration packet:",
        packet_id
    )


    if packet_id == 3:

        print(
            "[Bot] Server requested Finish Configuration"
        )

        finish_configuration(
            sock
        )


    elif packet_id == 0:

        print(
            "[Bot] Client Information related packet"
        )


    else:

        print(
            "[Bot] Unknown Configuration packet"
        )


def handle_play_packet(packet):

    print(
        "[Bot] PLAY packet received:",
        packet["id"]
    )


def handshake(sock):

    payload = b""


    payload += write_varint(
        PROTOCOL
    )


    payload += write_string(
        "localhost"
    )


    payload += PORT.to_bytes(
        2,
        "big"
    )


    payload += write_varint(
        2
    )


    send(
        sock,
        0x00,
        payload
    )


def login_start(sock, username):

    payload = write_string(
        username
    )


    send(
        sock,
        0x00,
        payload
    )


def login_acknowledged(sock):

    send(
        sock,
        0x03
    )


def finish_configuration(sock):

    send(
        sock,
        0x03
    )


def show_help():

    print()

    print(
        "Commands:"
    )

    print()

    print(
        " help    - Show commands"
    )

    print(
        " status  - Show bot status"
    )

    print(
        " state   - Show protocol state"
    )

    print(
        " packets - Show packet count"
    )

    print(
        " clear   - Clear screen"
    )

    print(
        " quit    - Disconnect"
    )

    print()


def command_loop(sock, username):

    show_help()


    while not stop_event.is_set():

        try:

            command = input(
                "> "
            )

        except EOFError:

            break


        command = command.strip().lower()


        if command == "help":

            show_help()


        elif command == "status":

            elapsed = 0

            if start_time:

                elapsed = (
                    time.time()
                    -
                    start_time
                )


            print()

            print(
                "========== BOT STATUS =========="
            )

            print(
                "Connected: True"
            )

            print(
                "Bot name:",
                username
            )

            print(
                "Server:",
                HOST,
                PORT
            )

            print(
                "Protocol:",
                PROTOCOL
            )

            print(
                "State:",
                state
            )

            print(
                "Packets:",
                packet_count
            )

            print(
                "Uptime:",
                f"{elapsed:.1f}s"
            )

            print(
                "================================"
            )

            print()


        elif command == "state":

            print(
                "[Bot] Current state:",
                state
            )


        elif command == "packets":

            print(
                "[Bot] Packets received:",
                packet_count
            )


        elif command == "clear":

            print(
                "\033[2J\033[H",
                end=""
            )


        elif command == "quit":

            print(
                "Stopping bot..."
            )

            break


        elif command == "":

            continue


        else:

            print(
                "Unknown command."
            )

            print(
                "Type help."
            )


def main():

    global start_time


    username = input(
        "Bot name: "
    )


    sock = socket.socket()


    try:

        print()
        print(
            "================================"
        )

        print(
            "       Java2Bedrock Test Bot"
        )

        print(
            "================================"
        )

        print()


        print(
            "Connecting..."
        )


        sock.connect(
            (
                HOST,
                PORT
            )
        )


        start_time = time.time()


        print(
            "Connected!"
        )


        set_state(
            "HANDSHAKE"
        )


        receiver = threading.Thread(
            target=receive_loop,
            args=(sock,),
            daemon=True
        )


        receiver.start()


        handshake(
            sock
        )


        print(
            "[Bot] Handshake sent"
        )


        set_state(
            "LOGIN"
        )


        login_start(
            sock,
            username
        )


        print(
            "[Bot] Login Start sent"
        )


        print()

        print(
            "Waiting for server..."
        )

        print()


        command_loop(
            sock,
            username
        )


    except KeyboardInterrupt:

        print()

        print(
            "Stopping bot..."
        )


    except Exception as e:

        print()

        print(
            "Bot error:"
        )

        print(
            e
        )


    finally:

        stop_event.set()


        try:

            sock.close()

        except OSError:

            pass


        if "receiver" in locals():

            receiver.join(
                timeout=2
            )


        print(
            "Disconnected"
        )


if __name__ == "__main__":

    main()
