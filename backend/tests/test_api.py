from app import config


def test_health_says_the_model_is_loaded(client):
    assert client.get("/api/health").json() == {"status": "ok", "model_loaded": True}


def test_empty_symptoms_show_the_required_message(client):
    for body in ({"symptoms": ""}, {"symptoms": "   "}, {"symptoms": []}, {}):
        response = client.post("/api/predict", json=body)
        assert response.status_code == 400
        assert response.json() == {"error": config.MESSAGE_NO_SYMPTOMS}


def test_predict_returns_at_least_three_conditions(client):
    response = client.post("/api/predict", json={"symptoms": "fever, cough, tired"})
    assert response.status_code == 200

    data = response.json()
    assert len(data["predictions"]) >= 3
    assert "condition" in data["predictions"][0]
    assert "confidence" in data["predictions"][0]
    assert "fatigue" in data["matched_symptoms"]   # "tired" was understood


def test_unknown_symptoms_give_the_cannot_predict_message(client):
    response = client.post("/api/predict", json={"symptoms": "banana"})
    assert response.status_code == 422
    assert response.json() == {"error": config.MESSAGE_CANNOT_PREDICT}


def test_missing_model_gives_the_cannot_predict_message(client_without_model):
    assert client_without_model.get("/api/health").json()["model_loaded"] is False

    response = client_without_model.post("/api/predict", json={"symptoms": "fever"})
    assert response.status_code == 503
    assert response.json() == {"error": config.MESSAGE_CANNOT_PREDICT}


def test_wrong_data_type_is_rejected(client):
    response = client.post("/api/predict", json={"symptoms": 123})
    assert response.status_code == 400
    assert response.json() == {"error": "Invalid request"}


def test_symptom_list_for_suggestions(client):
    symptoms = client.get("/api/symptoms").json()["symptoms"]
    assert "sore throat" in symptoms
    assert len(symptoms) == 35


def test_save_then_read_a_result(client):
    predicted = client.post("/api/predict", json={"symptoms": "sneezing, itchy eyes"}).json()

    saved = client.post("/api/results", json={
        "symptoms": predicted["matched_symptoms"],
        "predictions": predicted["predictions"],
    })
    assert saved.status_code == 201

    result_id = saved.json()["id"]
    assert client.get(f"/api/results/{result_id}").json()["symptoms"] == predicted["matched_symptoms"]
    assert len(client.get("/api/results").json()["results"]) == 1


def test_saving_bad_data_is_rejected(client):
    response = client.post("/api/results", json={"symptoms": [], "predictions": []})
    assert response.status_code == 400


def test_unknown_result_id_is_404(client):
    assert client.get("/api/results/999").status_code == 404


def test_sql_text_is_stored_as_plain_text(client):
    response = client.post("/api/results", json={
        "symptoms": ["x'); DROP TABLE results;--"],
        "predictions": [{"condition": "Test", "confidence": 0.5}],
    })
    assert response.status_code == 201
    assert len(client.get("/api/results").json()["results"]) == 1   # the table is still there


def test_web_page_is_served(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "HealthTrack" in response.text
    assert client.get("/app.js").status_code == 200
