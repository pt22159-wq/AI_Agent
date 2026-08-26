import os
import sys 
import asyncio
if sys.platform =="win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
os.environ["GOOGLE_API_KEY"] = " GoOGLE_API_KEY"
print("✅ GOOGLE_API_KEY set successfully.")

from google.adk.agents import Agent, LlmAgent
from google.adk.models.google_llm import Gemini
from google.genai import types
from google.adk.runners import InMemoryRunner, Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools import google_search
print("✅ADK component successfully initialized.")


 
retry_config=types.HttpRetryOptions(
    attempts=5,  # Maximum retry attempts
    exp_base=7,  # Delay multiplier
    initial_delay=1, # Initial delay before first retry (in seconds)
    http_status_codes=[429, 500, 503, 504] # Retry on these HTTP errors
)

root_agent = LlmAgent(

    name="research_agent",
    model=Gemini(model="models/gemini-2.5-flash",
    retry_options=retry_config,
    ),
    description="this sample agent came information from google",
    instruction="agent search for internet information from google search and answer the question in arabic",
    tools=[google_search]
)
print("✅ Root agent created successfully.")

IN_MEMORY_SESSION= InMemorySessionService()
runner = InMemoryRunner(agent=root_agent)
print("✅ Runner created.")
async def main():
    response = await runner.run_debug(
        "What is Agent Development Kit from Google? What languages is the SDK available in?"
    )

    print("✅ Response received.")
    print(response)

    response = await runner.run_debug("What's the weather in London?")
    print("✅ Response received.")
    print(response)
if __name__ =="__main__":
    asyncio.run(main())