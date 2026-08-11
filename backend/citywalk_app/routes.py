from flask import Blueprint, jsonify, request

from citywalk_app.config import logger
from citywalk_app.logging_utils import pretty_log_profile, pretty_log_route
from citywalk_app.services.llm import call_llm_for_dataset, call_llm_modify_existing_route
from citywalk_app.services.profile import build_profile_result
from citywalk_app.sessions import get_session, new_session, record_msg


bp = Blueprint("api", __name__)

@bp.route("/plan_route", methods=["GET"])
def plan_route():
    try:
        user_input = (request.args.get("user_input") or "").strip()
        user_tags = (request.args.get("user_tags") or "").strip()
        session_id = (request.args.get("session_id") or "").strip()

        if not user_input:
            return jsonify({"error": "请输入有效内容"}), 400

        session = get_session(session_id) if session_id else None
        if not session:
            session_id = new_session()
            session = get_session(session_id)

        record_msg(session, "user", user_input)

        output, actual_dist, actual_dur, poi_times = call_llm_for_dataset(user_tags, user_input)
        session["last_route"] = output

        pretty_log_route("/plan_route", output["pois"], actual_dist, actual_dur, user_input)

        return jsonify({"success": True,"session_id": session_id,"data": output})
    except Exception as e:
        logger.error(e)
        return jsonify({"error": "服务器内部错误"}), 500


@bp.route("/chat_route", methods=["POST"])
def chat_route():
    try:
        body = request.get_json(force=True, silent=True) or {}
        session_id = (body.get("session_id") or "").strip()
        user_turn = (body.get("user_input") or "").strip()
        user_tags = (body.get("user_tags") or "").strip()

        if not session_id:
            return jsonify({"error": "缺少session_id"}), 400
        if not user_turn:
            return jsonify({"error": "请输入内容"}), 400

        session = get_session(session_id)
        if not session or not session.get("last_route"):
            return jsonify({"error": "请先调用 plan_route"}), 400

        record_msg(session, "user", user_turn)

        output, actual_dist, actual_dur, poi_times = call_llm_modify_existing_route(
            session["last_route"], user_turn, user_tags
        )

        session["last_route"] = output

        pretty_log_route("/chat_route", output["pois"], actual_dist, actual_dur, user_turn)

        return jsonify({
            "success": True,
            "session_id": session_id,
            "data": output
        })

    except Exception as e:
        logger.error(e)
        return jsonify({"error": "服务器错误"}), 500



@bp.route("/profile", methods=["POST"])
def profile_api():
    data = request.get_json(force=True)
    result = build_profile_result(data.get("answers", {}))
    pretty_log_profile(result)
    return jsonify(result)


@bp.route("/")
def index():
    return "Citywalk 后端已启动。调用 /plan_route 或 /chat_route"
