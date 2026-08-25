# CityWalk Route Planner For Shanghai

## 目录结构

```text
citywalk_project/
  backend/    
  frontend/   
  scripts/    
  data/        
  docs/ 
```

backend core module：

```text
backend/
  app.py                   
  citywalk_app/
    config.py           
    routes.py             
    sessions.py           
    geo.py             
    probability.py        
    logging_utils.py      
    services/
      constraints.py     
      gaode.py           
      route_planner.py    
      llm.py         
      profile.py          
```

need：
- `NVIDIA_API_KEY`
- `GAODE_API_KEY`

## Main interfaces

- `GET /plan_route`：根据用户输入生成路线
- `POST /chat_route`：基于已有路线继续调整
- `POST /profile`：计算用户画像标签
