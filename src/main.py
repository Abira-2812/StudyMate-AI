
from agents import Runner
from src.agent import study_agent


def main():
    print("\n===== Welcome to StudyMate AI =====")
    print("Your personal AI study assistant!")
    print("Type 'exit' to quit.\n")

    while True:
        question = input("You: ")

        if question.lower() == "exit":
            print("StudyMate AI: Goodbye! Happy learning!")
            break

        try:
            result = Runner.run_sync(study_agent, question)
            print("\nStudyMate AI:", result.final_output, "\n")

        except Exception as e:
            print("\nError:", e, "\n")


if __name__ == "__main__":
    main()
