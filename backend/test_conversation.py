
import asyncio

from backend.conversation import (
    create_session,
    process_turn,
)


async def main():

    session = create_session()

    print("\n=== MARGARET CARE SIMULATION ===")
    print("Use fictional information only.")
    print("Type 'exit' to finish the session.\n")

    print(
        f"Margaret: {session.messages[0].content}"
    )

    while session.status == "active":

        student = input("\nStudent: ").strip()

        if student.lower() == "exit":
            session.status = "completed"
            break

        if not student:
            continue

        try:
            result = await process_turn(
                session,
                student,
            )

            speaker = (
                "Simulation"
                if result.out_of_character
                else "Margaret"
            )

            print(f"\n{speaker}: {result.reply}")

            print("\n--- Developer diagnostics ---")
            print(f"Trust: {session.state.trust}")
            print(f"Anxiety: {session.state.anxiety}")
            print(
                f"Reluctance: {session.state.reluctance}"
            )
            print(f"Consent: {session.state.consent}")
            print(f"Status: {session.status}")
            print(
                f"Latency: {result.latency_seconds}s"
            )

        except Exception as error:
            print(f"Error: {error}")

            if session.status != "active":
                break

    print("\n=== SESSION SUMMARY ===")

    print(f"Turns: {session.turn_count}")
    print(f"Status: {session.status}")
    print(f"Input tokens: {session.input_tokens}")
    print(f"Output tokens: {session.output_tokens}")
    print(f"LLM calls: {session.llm_calls}")
    print(
        f"Safety escalations: "
        f"{session.safety_escalations}"
    )

    if session.llm_calls:
        print(
            f"Mean LLM latency: "
            f"{session.llm_latency / session.llm_calls:.2f}s"
        )


    if session.turn_count:
        average = (
            session.total_latency
            / session.turn_count
        )
        print(f"Mean latency: {average:.2f}s")

    estimated_cost = (
        session.input_tokens * 0.20
        + session.output_tokens * 1.00
    ) / 1_000_000

    print(
        f"Estimated LLM cost: ${estimated_cost:.6f}"
    )



if __name__ == "__main__":
    asyncio.run(main())
