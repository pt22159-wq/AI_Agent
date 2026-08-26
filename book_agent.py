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
 
os.environ["GOOGLE_API_KEY"] = "Google_API_KEY"  # Ensure your Google API key is set in the environment
 

retry_config = types.HttpRetryOptions(
    attempts=5,  # Maximum retry attempts
    exp_base=7,  # Delay multiplier
    initial_delay=1,
    http_status_codes=[429, 500, 503, 504],  # Retry on these HTTP errors
)
async def main():
    def read_book(file_name):
        """
        Read the text from a book and extract 4-5 sentences of useful information.
        
        Args:
            file_name (str): The name of the file you need to read.
        """
        # فتح الملف في وضع القراءة ('r')
        with open(file_name, 'r', encoding='utf-8') as file:
            content = file.read() # قراءة كل النص وحفظه في المتغير
            
        return content # إرجاع النص للنموذج

    reading_agent = Agent(
            name="ReadingAgent",
            model=Gemini(
                model="gemini-2.5-flash",
                retry_options=retry_config
            ),
            instruction="""You are a book reading agent. Read the text provided below and extract 4-5 sentences of useful information.
            
            Text:book_text
            
            Output only the extracted sentences, with no additional commentary or explanation.""",
            output_key="extracted_info",  # Stores the extracted information in the state.
            tools=[FunctionTool(read_book)]
        )
    runner= InMemoryRunner(agent=reading_agent)
    prompt_text=await runner.run_debug(
               "Read the book 'sample_text.md' and extract 4-5 sentences of useful information.", verbose=True)


if __name__ == "__main__":
    asyncio.run(main())
