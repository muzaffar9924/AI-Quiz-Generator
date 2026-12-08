
import streamlit as st
import json
from groq import Groq

# ---------------------------------
# Page Configuration
# ---------------------------------
st.set_page_config(
    page_title="AI Quiz Generator",
    page_icon="🧠",
    layout="centered"
)

MODEL = "openai/gpt-oss-20b"

# ---------------------------------
# Custom Styling
# ---------------------------------
st.markdown("""
<style>
    .main {
        max-width: 900px;
        margin: auto;
    }

    .quiz-title {
        text-align: center;
        font-size: 36px;
        font-weight: bold;
        margin-bottom: 5px;
    }

    .quiz-subtitle {
        text-align: center;
        color: gray;
        margin-bottom: 30px;
    }

    .question-box {
        padding: 18px;
        border-radius: 10px;
        border: 1px solid #ddd;
        margin-bottom: 15px;
    }
</style>
""", unsafe_allow_html=True)


# ---------------------------------
# Generate Quiz Function
# ---------------------------------
def generate_quiz(api_key, topic, difficulty, count):

    client = Groq(api_key=api_key.strip())

    prompt = f"""
    Generate {count} multiple-choice quiz questions.

    Topic: {topic}
    Difficulty: {difficulty}

    Requirements:
    1. Each question must have exactly four options.
    2. Each question must have only one correct answer.
    3. Include a short explanation for the correct answer.
    4. Return valid JSON only.
    5. Do not include Markdown code blocks.

    Use this JSON structure:

    {{
        "questions": [
            {{
                "question": "Question text",
                "options": [
                    "Option A",
                    "Option B",
                    "Option C",
                    "Option D"
                ],
                "answer": "Option A",
                "explanation": "Explanation of the answer"
            }}
        ]
    }}
    """

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": "You are an expert quiz generator. Return valid JSON only."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.7,
        response_format={"type": "json_object"}
    )

    content = response.choices[0].message.content

    quiz_data = json.loads(content)

    questions = quiz_data.get("questions", [])

    if len(questions) != count:
        raise ValueError(
            f"Expected {count} questions but received {len(questions)}."
        )

    for question in questions:
        if (
            not isinstance(question.get("question"), str)
            or not isinstance(question.get("options"), list)
            or len(question["options"]) != 4
            or question.get("answer") not in question["options"]
            or not isinstance(question.get("explanation"), str)
        ):
            raise ValueError("The AI returned an invalid question format.")

    return questions


# ---------------------------------
# Application UI
# ---------------------------------
st.markdown(
    '<div class="quiz-title">🧠 AI Quiz Generator</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="quiz-subtitle">Generate intelligent quizzes using AI and Groq</div>',
    unsafe_allow_html=True
)

st.divider()

# API Key
st.subheader("🔑 Groq API Configuration")

groq_api_key = st.text_input(
    "Groq API Key",
    type="password",
    placeholder="Enter your Groq API Key (gsk_...)"
)

st.caption("Your API key is used for this session and is not saved by this app.")

st.divider()

# Quiz Settings
st.subheader("⚙️ Quiz Settings")

topic = st.text_input(
    "Enter Quiz Topic",
    placeholder="Example: Python, Laravel, JavaScript, Artificial Intelligence"
)

col1, col2 = st.columns(2)

with col1:
    difficulty = st.selectbox(
        "Difficulty Level",
        ["Easy", "Medium", "Hard"]
    )

with col2:
    number_of_questions = st.number_input(
        "Number of Questions",
        min_value=1,
        max_value=20,
        value=5,
        step=1
    )

# Generate button
generate_button = st.button(
    "🚀 Generate Quiz",
    type="primary",
    use_container_width=True
)


# ---------------------------------
# Generate Quiz
# ---------------------------------
if generate_button:

    if not groq_api_key.strip():
        st.error("Please enter your Groq API Key.")

    elif not topic.strip():
        st.error("Please enter a quiz topic.")

    else:
        try:
            with st.spinner("AI is generating your quiz..."):

                questions = generate_quiz(
                    groq_api_key,
                    topic,
                    difficulty,
                    int(number_of_questions)
                )

                st.session_state["quiz_questions"] = questions
                st.session_state["quiz_topic"] = topic
                st.session_state["quiz_submitted"] = False
                st.session_state["quiz_answers"] = {}

            st.success("Your quiz has been generated successfully!")

        except Exception as error:
            st.error(f"Unable to generate quiz: {error}")


# ---------------------------------
# Display Quiz
# ---------------------------------
if "quiz_questions" in st.session_state:

    questions = st.session_state["quiz_questions"]

    st.divider()

    st.header(f"📝 Quiz: {st.session_state['quiz_topic']}")

    st.write(f"Total Questions: {len(questions)}")

    with st.form("quiz_form"):

        user_answers = {}

        for index, question in enumerate(questions):

            st.markdown(
                f"**Question {index + 1}: {question['question']}**"
            )

            user_answers[index] = st.radio(
                "Select your answer:",
                question["options"],
                index=None,
                key=f"question_{index}"
            )

            st.divider()

        submitted = st.form_submit_button(
            "✅ Submit Quiz",
            use_container_width=True
        )

    if submitted:

        st.session_state["quiz_answers"] = user_answers
        st.session_state["quiz_submitted"] = True

    # ---------------------------------
    # Quiz Results
    # ---------------------------------
    if st.session_state.get("quiz_submitted", False):

        correct_answers = 0

        st.header("📊 Quiz Results")

        for index, question in enumerate(questions):

            selected_answer = st.session_state["quiz_answers"].get(index)

            correct_answer = question["answer"]

            if selected_answer == correct_answer:
                correct_answers += 1

        total_questions = len(questions)

        percentage = (correct_answers / total_questions) * 100

        st.metric(
            "Your Score",
            f"{correct_answers} / {total_questions}",
            f"{percentage:.1f}%"
        )

        st.progress(percentage / 100)

        if percentage >= 80:
            st.success("Excellent work! 🎉")
        elif percentage >= 50:
            st.info("Good effort! Keep practicing. 👍")
        else:
            st.warning("Keep learning and try again! 💪")

        st.divider()

        st.subheader("📖 Answer Review")

        for index, question in enumerate(questions):

            selected_answer = st.session_state["quiz_answers"].get(index)
            correct_answer = question["answer"]

            st.markdown(f"**Q{index + 1}: {question['question']}**")

            if selected_answer == correct_answer:
                st.success(f"Correct: {correct_answer}")
            else:
                st.error(f"Your answer: {selected_answer or 'Not answered'}")
                st.info(f"Correct answer: {correct_answer}")

            st.write(f"Explanation: {question['explanation']}")

            st.divider()

        if st.button("🔄 Generate New Quiz", use_container_width=True):
            del st.session_state["quiz_questions"]
            st.session_state["quiz_submitted"] = False
            st.session_state["quiz_answers"] = {}
            st.rerun()
