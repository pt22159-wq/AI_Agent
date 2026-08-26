import os
import sys 
import asyncio
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
from google.genai import types
from google.adk.agents import Agent, SequentialAgent, ParallelAgent, LoopAgent
from google.adk.models.google_llm import Gemini
 
 
from google.adk.tools import AgentTool,FunctionTool,google_search
from google.adk.runners import InMemoryRunner, Runner
print("✅ ADK components imported successfully.")
 
os.environ["GOOGLE_API_KEY"] = "Google_API_KEY"
 

retry_config = types.HttpRetryOptions(
    attempts=5,  # Maximum retry attempts
    exp_base=7,  # Delay multiplier
    initial_delay=1,
    http_status_codes=[429, 500, 503, 504],  # Retry on these HTTP errors
)
async def main():
    research_agent = Agent(
        name="ResearchAgent",
        model=Gemini(model_name="gemini-2.5-flash", retry_options=retry_config),
        instruction="""you are a research_agent.your task is to research from the famous web to get the best information about the topic that user asked for. 
        you can use google_search tool to get the information from the web. you should provide the information you found in a concise manner.""",
        output_key="research",  # Stores the extracted information in the state.
        tools= [google_search]
    )

    summarizer_agent= Agent(
        name="SummarizationAgent",
        model=Gemini(model_name="gemini-2.5-flash", retry_options=retry_config),
        instruction="""you are summarizaion_agent.your task is to summarize the information that research_agent found in 4-5 sentences in a concise manner. you should provide the summary in a clear and organized manner. ,
         research_agent={research}
         
        """
    )


    # مجرد تصور للهيكل البرمجي
    research_workflow = SequentialAgent(
        name="ResearchAndSummarizePipeline",
        sub_agents=[research_agent, summarizer_agent]

    )
    runner= InMemoryRunner(agent=research_workflow)
    prompt_text =await runner.run_debug(
        "Research the topic 'Artificial Intelligence in Healthcare' and summarize the findings in 4-5 sentences.", verbose=True)

if __name__ == "__main__":
    asyncio.run(main())