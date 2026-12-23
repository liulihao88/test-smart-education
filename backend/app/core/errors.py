class ApiException(Exception):
    def __init__(self,status,code,message,headers=None): self.status=status; self.code=code; self.message=message; self.headers=headers or {}
