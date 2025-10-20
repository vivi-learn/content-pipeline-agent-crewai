from crewai.flow.flow import Flow, listen, start, router, and_, or_
from pydantic import BaseModel

class MyFirstFlowState(BaseModel):
    user_id: int = 1
    ia_admin: bool = False

class MyFirstflow(Flow[MyFirstFlowState]):
    
    # 먼저 최초 실행
    @start()
    def first(self):
        print(self.state.user_id)
        # self.state["whatever"] = 1  # state를 통해 데이터 저장
        print('Helo')
        
    # first가 끝나면 second와 third가 병렬로 실행
    @listen(first)
    def second(self):
        self.state.user_id = 2
        #print(self.state["whatever"])   # state를 출력
        print('World')
    
    @listen(first)
    def third(self):
        print('!!!')
    
    # second와 third가 끝나면 final 실행
    # or을 쓰면 둘 중 하나만 끝나도 실행
    @listen(and_(second, third))
    def final(self):
        print(':)')
    
    # final이 끝나면 route 실행
    # even이면 even 핸들러, odd이면 odd 핸들러 실행
    @router(final)
    def route(self):
        if self.state.is_admin:
        #if self.state["whatever"] == 2: # state 값에 따라 라우팅
            return 'even'
        else:
            return 'odd'
    
    @listen('even')
    def hadle_even(self):
        print('even number')
    
    @listen('odd')
    def handle_odd(self):
        print('odd number')
        
flow = MyFirstflow()
flow.kickoff()

# flow를 plot으로 시각화
flow.plot()
