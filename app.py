
import streamlit as st
import json
from groq import Groq

st.set_page_config(
    page_title="AI Quiz Generator",
    page_icon="🧠",
    layout="centered"
)

# Groq models currently listed for free-tier text inference.
# Update this list when Groq changes its free-tier availability.
FREE_MODEL_IDS = [
    "openai/gpt-oss-20b",
    "openai/gpt-oss-120b",
    "qwen/qwen3.8-27b",
]

st.title("🧠 AI Quiz Generator")
st.write("Generate quizzes using your Groq API key and preferred AI model.")

# -------------------------------
# Session state
# -------------------------------
if "api_key" not in st.session_state:
    st.session_state.api_key = ""

if "models" not in st.session_state:
    st.session_state.models = []

if "quiz" not in st.session_state:
    st.session_state.quiz = None

if "selected_model" not in st.session_state:
    st.session_state.selected_model = None


# -------------------------------
# Step 1: API key
# -------------------------------
st.subheader("1. Enter Groq API Key")

api_key = st.text_input(
    "Groq API Key",
    type="password",
    placeholder="Enter your Groq API key"
)

if st.button("Load Available Free Models"):
    if not api_key.strip():
        st.error("Please enter your Groq API key.")
    else:
        try:
            client = Groq(api_key=api_key.strip())

            with st.spinner("Checking available models..."):
                response = client.models.list()

            available_ids = {
                model.id
                for model in response.data
                if getattr(model, "active", True)
            }

            free_models = [
                model_id
                for model_id in FREE_MODEL_IDS
                if model_id in available_ids
            ]

            if not free_models:
                st.error(
                    "No models from the configured free-tier list "
                    "were found for this API key. Check Groq's current "
                    "model availability and free-tier limits."
                )
                st.session_state.models = []
                st.session_state.quiz = None
            else:
                st.session_state.api_key = api_key.strip()
                st.session_state.models = free_models
                st.session_state.selected_model = free_models[0]
                st.session_state.quiz = None

                st.success("Models loaded successfully!")

        except Exception as e:
            st.error(f"Unable to load models: {str(e)}")


# -------------------------------
# Step 2: Select AI model
# -------------------------------
if st.session_state.models:

    st.divider()
    st.subheader("2. Select Free AI Model")

    selected_model = st.selectbox(
        "Choose your AI model",
        options=st.session_state.models,
        index=st.session_state.models.index(
            st.session_state.selected_model
        ) if st.session_state.selected_model in st.session_state.models else 0
    )

    st.session_state.selected_model = selected_model

    st.caption(f"Selected model: {selected_model}")


    # -------------------------------
    # Step 3: Quiz configuration
    # -------------------------------
    st.divider()
    st.subheader("3. Configure Your Quiz")

    topic = st.text_input(
        "Quiz Topic",
        placeholder="e.g. Python, Laravel, Artificial Intelligence"
    )

    col1, col2 = st.columns(2)

    with col1:
        difficulty = st.selectbox(
            "Difficulty",
            ["Easy", "Medium", "Hard"]
        )

    with col2:
        count = st.selectbox(
            "Number of Questions",
            [5, 10, 15, 20]
        )


    # -------------------------------
    # Step 4: Generate quiz
    # -------------------------------
    if st.button("🚀 Generate Quiz", type="primary"):

        if not topic.strip():
            st.warning("Please enter a quiz topic.")
        else:
            try:
                client = Groq(
                    api_key=st.session_state.api_key
                )

                prompt = f"""
                Generate {count} multiple-choice quiz questions
                about: {topic}

                Difficulty: {difficulty}

                Return ONLY valid JSON in this exact structure:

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
                            "correct_answer": "Option A",
                            "explanation": "Explanation of the answer"
                        }}
                    ]
                }}

                Requirements:
                - Generate exactly {count} questions.
                - Every question must have exactly 4 options.
                - Only one option must be correct.
                - correct_answer must exactly match one option.
                - Include a clear explanation.
                - Do not include Markdown or text outside JSON.
                """

                with st.spinner("AI is generating your quiz..."):

                    response = client.chat.completions.create(
                        model=st.session_state.selected_model,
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
                        response_format={"type": "json_object"},
                        temperature=0.7,
                        max_completion_tokens=8000
                    )

                    result = response.choices[0].message.content
                    quiz_data = json.loads(result)

                    questions = quiz_data.get("questions", [])

                    if len(questions) != count:
                        raise ValueError(
                            f"Expected {count} questions, "
                            f"but received {len(questions)}."
                        )

                    for question in questions:
                        if (
                            len(question.get("options", [])) != 4
                            or question.get("correct_answer")
                            not in question.get("options", [])
                        ):
                            raise ValueError(
                                "AI returned an invalid question format."
                            )

                    st.session_state.quiz = quiz_data

                st.success("Your quiz has been generated!")

            except json.JSONDecodeError:
                st.error("AI returned invalid JSON. Please try again.")

            except Exception as e:
                st.error(f"Quiz generation failed: {str(e)}")


# -------------------------------
# Step 5: Display quiz
# -------------------------------
if st.session_state.quiz:

    st.divider()
    st.subheader("📝 Your Quiz")

    questions = st.session_state.quiz["questions"]

    with st.form("quiz_form"):

        answers = {}

        for index, question in enumerate(questions):

            st.markdown(
                f"**Q{index + 1}. {question['question']}**"
            )

            answers[index] = st.radio(
                "Select your answer:",
                question["options"],
                key=f"answer_{index}",
                index=None
            )

            st.divider()

        submitted = st.form_submit_button(
            "Submit Quiz",
            type="primary"
        )

    if submitted:

        score = 0

        for index, question in enumerate(questions):
            if answers[index] == question["correct_answer"]:
                score += 1

        percentage = (score / len(questions)) * 100

        st.subheader("🏆 Quiz Results")

        st.metric(
            "Your Score",
            f"{score}/{len(questions)}"
        )

        st.progress(int(percentage))

        st.write(f"**Percentage: {percentage:.1f}%**")

        if percentage >= 80:
            st.success("Excellent work! 🎉")
        elif percentage >= 50:
            st.info("Good effort! Keep practicing.")
        else:
            st.warning("Keep learning and try again!")

        st.subheader("Answer Review")

        for index, question in enumerate(questions):

            user_answer = answers[index]
            correct_answer = question["correct_answer"]

            st.markdown(
                f"**Q{index + 1}. {question['question']}**"
            )

            if user_answer == correct_answer:
                st.success(f"Correct: {correct_answer}")
            else:
                st.error(
                    f"Your answer: {user_answer or 'Not answered'}"
                )
                st.info(f"Correct answer: {correct_answer}")

            st.write(
                f"**Explanation:** {question['explanation']}"
            )
            st.divider()

    if st.button("Generate Another Quiz"):
        st.session_state.quiz = None
        st.rerun()
