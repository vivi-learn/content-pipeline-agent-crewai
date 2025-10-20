from typing import List
from crewai.flow.flow import Flow, listen, start, router, and_, or_
from crewai import Agent
from pydantic import BaseModel
from crewai import LLM
from tools import search_tool
from seo_crew import SeoCrew
from virality_crew import ViralityCrew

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
    score:int = 0
    research:str = ""
    score:Score | None = None
    
    # Content
    blog_post: BlogPost | None = None
    tweet:Tweet | None = None
    linkedin_post:LinkedInPost | None = None

class ContentPipelineFlow(Flow[ContentPipelineState]):
    @start()
    def init_content_pipeline(self):
        if self.state.content_type not in ["tweet", "blog", "linkedin"]:
            raise ValueError("Unsupported content type")
        
        if self.state.topic == "":
            raise ValueError("Topic cannot be empty")
        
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
        tweet = self.state.tweet
        
        llm = LLM(model="openai/gpt-5-mini", response_format=Tweet)
        
        if tweet is None:
            # make it
            result = llm.call(
                f"""
            Make a tweet on the topic {self.state.topic} using the following research:

            <research>
            ================
            {self.state.research}
            ================
            </research>
            """
            )
        else:
            result = llm.call(
                f"""
            You wrote this tweet that can go viral on the topic {self.state.topic}, but it does not have a good virality score because of {self.state.score.reason} 
            
            Improve it.

            <blog tweet>
            {self.state.tweet.model_dump_json()}
            </blog tweet>

            Use the following research.

            <research>
            ================
            {self.state.research}
            ================
            </research>
            """
            )   
        
        self.state.tweet = Tweet.model_validate_json(result)
        
    @listen(or_("make_linkedin","remake_linkedin"))
    def hadle_make_linkedin(self):
        # if linkedin post has been made, show the old one to the ai and ask it to improve, else
        # just ask to create.
        
        linkedin_post = self.state.linkedin_post
        
        llm = LLM(model="openai/gpt-5-mini", response_format=LinkedInPost)
        
        if linkedin_post is None:
            # make it
            result = llm.call(
                f"""
            Make a linkedin post on the topic {self.state.topic} using the following research:

            <research>
            ================
            {self.state.research}
            ================
            </research>
            """
            )
        else:
            result = llm.call(
                f"""
            You wrote this linkedin post that can go viral on the topic {self.state.topic}, but it does not have a good virality score because of {self.state.score.reason} 
            
            Improve it.

            <blog linkedin post>
            {self.state.linkedin_post.model_dump_json()}
            </blog linkedin post>

            Use the following research.

            <research>
            ================
            {self.state.research}
            ================
            </research>
            """
            )   
        
        self.state.linkedin_post = LinkedInPost.model_validate_json(result)
    
    @listen(or_("make_blog","remake_blog"))
    def hadle_make_blog(self):
        # if blog post has been made, show the old one to the ai and ask it to improve, else
        # just ask to create.        
        blog_post = self.state.blog_post
        
        llm = LLM(model="openai/gpt-5-mini", response_format=BlogPost)
        
        if blog_post is None:
            # make it
            result = llm.call(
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
            result = llm.call(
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
        
        self.state.blog_post = BlogPost.model_validate_json(result)
        
    @listen(hadle_make_blog)
    def check_seo(self):
        result = SeoCrew().crew().kickoff(
            inputs={
                "topic":self.state.topic,
                "blog_post":self.state.blog_post.model_dump_json()
            }
        )
        
        # 결과가 pydantic Score로 전달된다. 
        # 마지막 task의 결과가 최종 결과이므로 result로 가져옴
        self.state.score = result.pydantic
    
    @listen(or_(hadle_make_tweet, hadle_make_linkedin))
    def check_virality(self):
        result = (
            ViralityCrew()
            .crew()
            .kickoff(
                inputs={
                    "topic": self.state.topic,
                    "content_type": self.state.content_type,
                    "content": (
                        self.state.tweet
                        if self.state.contenty_type == "tweet"
                        else self.state.linkedin_post
                    ),
                }
            )
        )
        
        # 결과가 pydantic Score로 전달된다. 
        # 마지막 task의 결과가 최종 결과이므로 result로 가져옴
        self.state.score = result.pydantic
        
    @router(or_(check_seo, check_virality))
    def score_router(self):

        content_type = self.state.content_type
        score = self.state.score

        if score.score >= 6:
            return "check_passed"
        else:
            if content_type == "blog":
                return "remake_blog"
            elif content_type == "linkedin":
                return "remake_linkedin"
            else:
                return "remake_tweet"
    
    # @router(or_(hadle_make_tweet, hadle_make_linkedin, hadle_make_blog))
    # def lenth_router(self):
    #     if self.state.content_type == "tweet" and len(self.state.tweet.content) > 150:
    #         return "remake_tweet"
    #     elif self.state.content_type == "blog"and len(self.state.blog_post.model_dump_json()) > 800:
    #         return "remake_blog"
    #     elif self.state.content_type == "linkedin"and len(self.state.linkedin_post.content) > 500:
    #         return "remake_linkedin"
    
    @listen("check_passed")
    def finalize_content(self):
        """Finalize the content"""
        print("🎉 Finalizing content...")

        if self.state.content_type == "blog":
            print(f"📝 Blog Post: {self.state.blog_post.title}")
            print(f"🔍 SEO Score: {self.state.score.score}/100")
        elif self.state.content_type == "tweet":
            print(f"🐦 Tweet: {self.state.tweet}")
            print(f"🚀 Virality Score: {self.state.score.score}/100")
        elif self.state.content_type == "linkedin":
            print(f"💼 LinkedIn: {self.state.linkedin_post.title}")
            print(f"🚀 Virality Score: {self.state.score.score}/100")

        print("✅ Content ready for publication!")
        return (
            self.state.linkedin_post
            if self.state.content_type == "linkedin"
            else (
                self.state.tweet
                if self.state.content_type == "tweet"
                else self.state.blog_post
            )
        )
        
flow = ContentPipelineFlow()

flow.kickoff(
    inputs = {
        "content_type": "blog", 
        "topic": "Elon Musk's Tesla"
    }
)


#flow.plot()