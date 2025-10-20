from typing import List
from crewai.flow.flow import Flow, listen, start, router, and_, or_
from crewai import Agent
from pydantic import BaseModel
from crewai import LLM
from tools import search_tool

class BlogPost(BaseModel):
    title: str
    subtitle: str
    sections: List[str]

class Tweet(BaseModel):
    content: str
    hashtags: str

class LinkedInPost(BaseModel):
    hook: str
    content: str
    call_to_action: str
    
class Score(BaseModel):
    score: int = 0
    reaon:str = ""
    
class ContentPipelineState(BaseModel):
    #Inputs
    content_type: str = ""
    topic: str = ""
    
    # Internal State
    max_length: int = 0
    score:int = 0
    research:str = ""
    score:Score | None = None
    
    # Content
    blog_post: BlogPost | None = None
    tweet:str = ""
    linkedin_post:str =""

class ContentPipelineFlow(Flow[ContentPipelineState]):
    @start()
    def init_content_pipeline(self):
        if self.state.content_type not in ["tweet", "blog", "linkedin"]:
            raise ValueError("Unsupported content type")
        
        if self.state.topic == "":
            raise ValueError("Topic cannot be empty")
        
        if self.state.content_type == "tweet":
            self.state.max_length = 150
        elif self.state.content_type == "blog":
            self.state.max_length = 800
        elif self.state.content_type == "linkedin":
            self.state.max_length = 500
        
    @listen(init_content_pipeline)
    def conduct_research(self):
        researcher = Agent(
            role="Head Researcher",
            backstory="You're like a digital detective who loves digging up fascinating facts and insights. You have a knack for finding the good stuff that others miss.",
            goal=f"Find the most interesting and useful info about {self.state.topic}",
            tools=[search_tool],
        )
        
        self.state.research = researcher.kickoff(f"Find the most interesting and useful info about {self.state.topic}")
        
    @router(conduct_research)
    def conduct_research_router(self):
        content_type = self.state.content_type
        
        if content_type == "tweet":
            return "make_tweet"
        elif content_type == "blog":
            return "make_blog"
        elif content_type == "linkedin":
            return "make_linkedin"
        
    @listen(or_("make_tweet","remake_tweet"))
    def hadle_make_tweet(self):
        # if tweet post has been made, show the old one to the ai and ask it to improve, else
        # just ask to create.
        print("making tweet...")
        
    @listen(or_("make_linkedin","remake_linkedin"))
    def hadle_make_linkedin(self):
        # if linkedin post has been made, show the old one to the ai and ask it to improve, else
        # just ask to create.
        print("making linkedin post...")
    
    @listen(or_("make_blog","remake_blog"))
    def hadle_make_blog(self):
        # if blog post has been made, show the old one to the ai and ask it to improve, else
        # just ask to create.        
        blog_post = self.state.blog_post
        
        llm = LLM(model="openai/gpt-5-mini", response_format=BlogPost)
        
        if blog_post is None:
            # make it
            self.state.blog_post = llm.call(
                f"""
            Make a blog post on the topic {self.state.topic} using the following research:

            <research>
            ================
            {self.state.research}
            ================
            </research>
            """
            )
        else:
            self.state.blog_post = llm.call(
                f"""
            You wrote this blog post on {self.state.topic}, but it does not have a good SEO score because of {self.state.score.reason} 
            
            Improve it.

            <blog post>
            {self.state.blog_post.model_dump_json()}
            </blog post>

            Use the following research.

            <research>
            ================
            {self.state.research}
            ================
            </research>
            """
            )
            
        
    @listen(hadle_make_blog)
    def check_seo(self):
        print(self.state.blog_post)
        print("===============")
        print(self.state.research)
        print("===============")
        
        print("checking SEO...")
    
    @listen(or_(hadle_make_tweet, hadle_make_linkedin))
    def check_virality(self):
        print("checking Virality...")
        
    @router(or_(check_seo, check_virality))
    def score_router(self):

        content_type = self.state.content_type
        score = self.state.score

        if score >= 8:
            return "check_passed"
        else:
            if content_type == "blog":
                return "remake_blog"
            elif content_type == "linkedin":
                return "remake_linkedin"
            else:
                return "remake_tweet"
    
    
    @listen("check_passed")
    def finalize_content(self):
        print("finalizing content...")
        
flow = ContentPipelineFlow()

flow.kickoff(
    inputs = {
        "content_type": "blog", 
        "topic": "Elon Musk's Tesla"
    }
)


#flow.plot()