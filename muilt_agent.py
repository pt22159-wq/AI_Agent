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
# This agent runs ONCE at the beginning to create the first draft.
    initial_writer_agent = Agent(
        name="InitialWriterAgent",
        model=Gemini(
            model="gemini-2.5-flash",
            retry_options=retry_config
       ), 
        instruction="""Based on the user's prompt, write the first draft of a short story (around 100-150 words).
        Output only the story text, with no introduction or explanation.""",
        #الجوهر المعماري الخفي (Nuance): هذا السطر هو حلقة الوصل الديناميكية! بدلاً من تبخير مخرجات الكاتب، يوجه هذا المعامل إطار العمل لأخذ النص الناتج وحفظه تلقائياً في قاموس "حالة الجلسة" (Shared Session State) تحت الاسم الرمزي current_story
        output_key="current_story",  # Stores the first draft in the state.ولاحظ بدون اقواس بعدين نحطهن...
    )

    print("✅ initial_writer_agent created.")

# This agent's only job is to provide feedback or the approval signal. It has no tools.
    critic_agent =  Agent(
        name="CriticAgent",
        model=Gemini(
            model="gemini-3.5-flash-lite",
            retry_options=retry_config
        ),
        #السر بالاواس لكي تستخدم للحقن الحرفي للقصة
        instruction="""You are a constructive story critic. Review the story provided below.

        Story: {current_story}
        
        Evaluate the story's plot, characters, and pacing.
        - If the story is well-written and complete, you MUST respond with the exact phrase: "APPROVED"
        - Otherwise, provide 2-3 specific, actionable suggestions for improvement.""",
        output_key="critique",  # Stores the feedback in the state.
    )

    print("✅ critic_agent created.")

    # This is the function that the RefinerAgent will call to exit the loop.
    def exit_loop():


        #هذا مو مجرد نص  عادي للمبرمجين هذا نص يٌوخذ ويحول الى صيغة JSONويسلمه لللمنوذج وانت تعرف ليش بهذا الصيغة
        """Call this function ONLY when the critique is 'APPROVED', indicating the story is finished and no more changes are needed."""
        return {"status": "approved", "message": "Story approved. Exiting refinement loop."}


    print("✅ exit_loop function created.")

    # This agent refines the story based on critique OR calls the exit_loop function.
    refiner_agent = Agent(
        name="RefinerAgent",
        model=Gemini(
            model="gemini-3.5-flash-lite",
            retry_options=retry_config
        ),
        instruction="""You are a story refiner. You have a story draft and critique.
        
        Story Draft: {current_story}
        Critique: {critique}
        
        Your task is to analyze the critique.
        - IF the critique is EXACTLY "APPROVED", you MUST call the exit_loop function and nothing else.
        - OTHERWISE, rewrite the story draft to fully incorporate the feedback from the critique.""",
        output_key="current_story",  # It overwrites the story with the new, refined version.
        tools=[
            FunctionTool(exit_loop)
        ],  # The tool is now correctly initialized with the function reference.
    )

    print("✅ refiner_agent created.")
    #الهدف: بناء المحرك الدائري المنسق للتكرار. هذا الكلاس الخاص بإطار العمل يتولى إدارة السجال بين الوكلاء المسجلين بداخله بالتناوب.
    # The LoopAgent contains the agents that will run repeatedly: Critic -> Refiner.
    story_refinement_workflow = LoopAgent(
        name="StoryRefinementLoop",
        sub_agents=[critic_agent, refiner_agent],
        max_iterations=2,  # Prevents infinite loops
    )
    #الهدف: تشييد الهيكل التوالي العام للتطبيق.النهائي منذ البداية حتى النهاية
    # The root agent is a SequentialAgent that defines the overall workflow: Initial Write -> Refinement Loop.
    root_agent = SequentialAgent(
        name="StoryPipeline",
        sub_agents=[initial_writer_agent, story_refinement_workflow],
    )

    print("✅ Loop and Sequential Agents created.")

    
    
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


if __name__=="__main__":
    asyncio.run(main())