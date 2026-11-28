from fastapi import APIRouter, Depends, Request, HTTPException
from sqlalchemy.orm import Session
from src.db.session import get_db
from src.manager.ai_model_manager import AIModelManager, to_response_dict
from src.utils.logger import logger

router = APIRouter()

@router.get("/ai_models")
def list_ai_models(db: Session = Depends(get_db)):
    logger.info("list_ai_models: AIモデル一覧取得処理を開始します。")
    try:
        models = AIModelManager.get_all_models(db)
        logger.info(f"list_ai_models: {len(models)}件のAIモデルを取得しました。")
        return {"ai_models": [to_response_dict(m) for m in models]}
    except Exception as e:
        logger.error(f"list_ai_models: 取得処理中にエラーが発生しました: {e}")
        raise HTTPException(status_code=500, detail="AIモデル一覧の取得中にエラーが発生しました。")

@router.get("/ai_models/{model_id}")
def get_ai_model(model_id: int, db: Session = Depends(get_db)):
    logger.info(f"get_ai_model: ID={model_id} のAIモデル取得処理を開始します。")
    try:
        model = AIModelManager.get_model_by_id(db, model_id)
        if not model:
            logger.info(f"get_ai_model: ID={model_id} のAIモデルは見つかりませんでした。")
            raise HTTPException(status_code=404, detail="AIModel not found")
        logger.info(f"get_ai_model: AIモデル {model.name} を取得しました。")
        return {"ai_model": to_response_dict(model)}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"get_ai_model: 取得処理中にエラーが発生しました: {e}")
        raise HTTPException(status_code=500, detail="AIモデルの取得中にエラーが発生しました。")

@router.post("/ai_models")
async def create_ai_model(request: Request, db: Session = Depends(get_db)):
    logger.info("create_ai_model: AIモデル追加リクエストの処理を開始します。")
    body = await request.json()
    if "apiKey" in body:
        body["api_key"] = body.pop("apiKey")
    if "promptFormat" in body:
        body["api_request_format"] = body.pop("promptFormat")
    try:
        model = AIModelManager.add_model(db, body)
        logger.info(f"create_ai_model: AIモデル {model.name} の追加が完了しました。")
        return {"ai_model": to_response_dict(model)}
    except ValueError as e:
        logger.error(f"create_ai_model: バリデーションエラー: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"create_ai_model: 追加処理中にエラーが発生しました: {e}")
        raise HTTPException(status_code=500, detail="AIモデルの追加中にエラーが発生しました。")

@router.put("/ai_models/{model_id}")
async def update_ai_model(model_id: int, request: Request, db: Session = Depends(get_db)):
    logger.info(f"update_ai_model: ID={model_id} のAIモデル更新リクエストの処理を開始します。")
    body = await request.json()
    if "apiKey" in body:
        body["api_key"] = body.pop("apiKey")
    if "promptFormat" in body:
        body["api_request_format"] = body.pop("promptFormat")
    try:
        model = AIModelManager.update_model(db, model_id, body)
        if not model:
            logger.info(f"update_ai_model: ID={model_id} のAIモデルは見つかりませんでした。")
            raise HTTPException(status_code=404, detail="AIModel not found")
        logger.info(f"update_ai_model: AIモデル {model.name} の更新が完了しました。")
        return {"ai_model": to_response_dict(model)}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"update_ai_model: 更新処理中にエラーが発生しました: {e}")
        raise HTTPException(status_code=500, detail="AIモデルの更新中にエラーが発生しました。")

@router.delete("/ai_models/{model_id}")
def delete_ai_model(model_id: int, db: Session = Depends(get_db)):
    logger.info(f"delete_ai_model: ID={model_id} のAIモデル削除リクエストの処理を開始します。")
    try:
        result = AIModelManager.delete_model(db, model_id)
        if not result:
            logger.info(f"delete_ai_model: ID={model_id} のAIモデルは見つかりませんでした。")
            raise HTTPException(status_code=404, detail="AIModel not found")
        logger.info(f"delete_ai_model: ID={model_id} のAIモデル削除が完了しました。")
        return {"result": True}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"delete_ai_model: 削除処理中にエラーが発生しました: {e}")
        raise HTTPException(status_code=500, detail="AIモデルの削除中にエラーが発生しました。")
