import os
import sys
import asyncio
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
os.environ["GOOGLE_API_KEY"] = "GOOGLE_API_KEY"
from google.genai import types
from google.adk.agents import Agent, LlmAgent,SequentialAgent, ParallelAgent,LoopAgent
from google.adk.models import Gemini
from google.adk.sessions import InMemorySessionService
from google.adk.tools import AgentTool, FunctionTool, google_search
from google.adk.runners import InMemoryRunner


print("✅ ADK components imported successfully.")



retry_config =types.HttpRetryOptions(
    attempts=5,
    exp_base=7,
    initial_delay=1,
    http_status_codes=[429,500,503,504]
)

async def main():
    mohammad_thinker= Agent(
    name="MohammadThinker",
    model=Gemini(model_name="gemini-2.5-flash",retry_options=retry_config),
    instruction="""Create a blog outline for the given topic with:
    1. A catchy headline
    2. An introduction hook
    3. 3-5 main sections with 2-3 bullet points for each
    4. A concluding thought""", 
    output_key="blog_draft",  # Stores the extracted information in the state.
    )
    print("✅ MohammadThinker agent created successfully.")
    writer_agent =Agent(
    name="WriterAgent",
    model=Gemini(model_name="gemini-2.5-flash",retry_options=retry_config), 
    instruction="""Following this outline strictly: {blog_draft}
    Write a brief, 200 to 300-word blog post with an engaging and informative tone. 
    output_key="written_blog"
    """
    )

    print("✅ WriterAgent agent created successfully.")


    # Editor Agent: Edits and polishes the draft from the writer agent.
    editor_agent = Agent(
    name="EditorAgent",
    model=Gemini(
        model="gemini-3.5-flash-lite",
        retry_options=retry_config
    ),
    instruction="""Edit this draft: {written_blog}
    Your task is to polish the text by fixing any grammatical errors, improving the flow and sentence structure, and enhancing overall clarity.""",
    output_key="edited_blog"
    )
    print("✅ EditorAgent agent created successfully.")

    root_agent= SequentialAgent(
    name="outline_writer_editor_pipeline",
    sub_agents= [mohammad_thinker,writer_agent,editor_agent]
    )
    print("✅ Root agent created successfully.")


    runner= InMemoryRunner(agent=root_agent)
    respone= await runner.run_debug(
    "Write a blog post about the benefits of multi-agent systems for software developers"
    )
    print("✅ Blog post generation completed successfully.")
if __name__=="__main__":
    asyncio.run(main())