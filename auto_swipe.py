'''
Created by Frederikme (TeetiFM)

This script is meant to be user friendly for beginning users.
Definitly take a look at quickstart.py for more features!
'''

import argparse
from pathlib import Path

from tinderbotz.session import Session, ManualInterventionRequired
from selenium.common.exceptions import InvalidSessionIdException, NoSuchWindowException

if __name__ == "__main__":

    parser = argparse.ArgumentParser(description="Automacao com login manual ou sessao salva.")
    parser.add_argument("--headless", action="store_true", help="Usa login salvo sem abrir janela")
    args = parser.parse_args()
    session = None
    try:
        session = Session(
            headless=args.headless,
            user_data=str(Path(__file__).resolve().parent / "chrome_profile"),
        )
        print("Para cancelar a qualquer momento, pressione Ctrl+C neste terminal.")
    
        session.login_manually()
        answer = input("Login concluido. Iniciar ate 3000 likes? Digite s para iniciar: ")
        if answer.strip().lower() == "s":
            session.like(amount=3000, ratio="100%", sleep=0.2)

    except ManualInterventionRequired as error:
        print("\n{}".format(error))
    except (KeyboardInterrupt, EOFError):
        print("\nExecucao cancelada pelo usuario.")
    except (InvalidSessionIdException, NoSuchWindowException):
        print("\nNavegador fechado. Execucao encerrada.")
    finally:
        if session is not None:
            session.close()
