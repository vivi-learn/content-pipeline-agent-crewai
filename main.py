from crewai.flow.flow import Flow, listen, start, router, and_, or_
from pydantic import BaseModel

class ContentPipelineState(BaseModel):
    #Inputs
    content_type: str = ""
    topic: str = ""
    
    # Internal State
    max_length: int = 0
    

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
        print("Reserching...")
        return True
        
    @router(conduct_research)
    def router(self):
        content_type = self.state.content_type
        
        if content_type == "tweet":
            return "make_tweet"
        elif content_type == "blog":
            return "make_blog"
        elif content_type == "linkedin":
            return "make_linkedin"
    
    @listen("make_blog")
    def hadle_make_blog(self):
        print("making blog...")
        
    @listen("make_tweet")
    def hadle_make_tweet(self):
        print("making tweet...")
        
    @listen("make_linkedin")
    def hadle_make_linkedin(self):
        print("making linkedin post...")
        
    @listen(hadle_make_blog)
    def check_seo(self):
        print("checking SEO...")
    
    @listen(or_(hadle_make_tweet, hadle_make_linkedin))
    def check_virality(self):
        print("checking Virality...")
        
    @listen(or_(check_seo, check_virality))
    def finalize_content(self):
        print("finalizing content...")
        
flow = ContentPipelineFlow()

# flow.kickoff(
#     inputs = {
#         "content_type": "tweet", 
#         "topic": "AI Dog Training"
#     }
# )


flow.plot()