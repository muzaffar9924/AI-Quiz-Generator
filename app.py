
import os
import json
import streamlit as st
from groq import Groq
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# App configuration
st.set_page_config(
    page_title="AI Quiz Generator",
    page_icon="🧠",
    layout="centered"
)

MODEL = "openai/gpt-oss-20b"

# Initialize session state
if "quiz" not in st.session_state:
    st.session_state.quiz = None

if "submitted" not in st.session_state:
    st.session_state.submitted = False


# Application UI
st.title("🧠 AI Quiz Generator")
st.caption("Generate interactive quizzes instantly with AI.")

st.divider()

# Sidebar
with st.sidebar:
    st.header("About")
    st.write(
        "AI Quiz Generator creates multiple-choice "
        "quizzes on any topic using Groq AI."
    )
    st.caption("Powered by Groq API")
    st.caption(f"Model: {MODEL}")


# Quiz configuration
st.subheader("Create Your Quiz")

topic = st.text_input(
    "Enter Quiz Topic",
    placeholder="e.g. Python Programming, Artificial Intelligence"
)

col1, col2 = st.columns(2)

with col1:
    difficulty = st.selectbox(
        "Difficulty",
        ["Easy", "Medium", "Hard"]
    )

with col2:
    number_of_questions = st.selectbox(
        "Number of Questions",
        [5, 10, 15, 20]
    )


def generate_quiz(topic, difficulty, count):
    """Generate quiz questions using Groq."""

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError(
            "GROQ_API_KEY is missing. Add it to your .env file."
        )

    client = Groq(api_key=api_key)

    prompt = f"""
    Generate {count} multiple-choice quiz questions.

    Topic: {topic}
    Difficulty: {difficulty}

    Requirements:
    1. Each question must have exactly four options.
    2. Only one option must be correct.
    3. Questions must be relevant to the topic.
    4. Provide a clear explanation for each answer.
    5. Do not repeat questions.

    Return valid JSON using this structure:

    {{
        "questions": [
            {{
                "question": "Question text",
                "options": {{
                    "A": "Option A",
                    "B": "Option B",
                    "C": "Option C",
                    "D": "Option D"
                }},
                "answer": "A",
                "explanation": "Explanation of the correct answer"
            }}
        ]
    }}
    """

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an expert quiz generator. "
                    "Return only valid JSON matching the "
                    "requested structure."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.5,
        response_format={"type": "json_object"}
    )

    result = response.choices[0].message.content

    return json.loads(result)


# Generate button
if st.button("✨ Generate Quiz", type="primary", use_container_width=True):

    if not topic.strip():
        st.warning("Please enter a quiz topic.")

    else:
        try:
            with st.spinner("Generating your quiz..."):
                st.session_state.quiz = generate_quiz(
                    topic,
                    difficulty,
                    number_of_questions
                )

                st.session_state.submitted = False

            st.success("Your quiz has been generated!")

        except Exception as e:
            st.error(f"Something went wrong: {str(e)}")


# Display quiz
if st.session_state.quiz:

    st.divider()
    st.subheader(f"📝 Quiz: {topic}")

    questions = st.session_state.quiz.get("questions", [])

    if not questions:
        st.error("No questions were generated.")
    else:
        with st.form("quiz_form"):

            user_answers = {}

            for index, question in enumerate(questions):

                st.markdown(
                    f"**Q{index + 1}. {question['question']}**"
                )

                options = question["options"]

                user_answers[index] = st.radio(
                    "Select your answer:",
                    options=list(options.keys()),
                    format_func=lambda key, opts=options:
                        f"{key}. {opts[key]}",
                    key=f"question_{index}"
                )

                st.write("")

            submitted = st.form_submit_button(
                "Submit Answers",
                type="primary",
                use_container_width=True
            )

        if submitted:
            st.session_state.submitted = True
            st.session_state.user_answers = user_answers

        # Results
        if st.session_state.submitted:

            st.divider()
            st.subheader("📊 Quiz Results")

            score = 0

            for index, question in enumerate(questions):

                selected = st.session_state.user_answers[index]
                correct = question["answer"].upper()

                if selected.upper() == correct:
                    score += 1
                    st.success(
                        f"Q{index + 1}: Correct!"
                    )
                else:
                    st.error(
                        f"Q{index + 1}: Incorrect. "
                        f"Correct answer: {correct}"
                    )

                st.info(
                    f"Explanation: {question['explanation']}"
                )

            total = len(questions)
            percentage = (score / total) * 100

            st.divider()

            st.metric(
                "Your Score",
                f"{score} / {total}"
            )

            st.progress(int(percentage))

            st.write(f"**Percentage: {percentage:.1f}%**")

            if percentage >= 80:
                st.balloons()
                st.success("Excellent performance!")
            elif percentage >= 50:
                st.info("Good effort! Keep practicing.")
            else:
                st.warning("Keep learning. You can improve!")
