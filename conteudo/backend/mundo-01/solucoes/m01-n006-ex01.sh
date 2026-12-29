cat >> ~/api/openapi.yaml <<'FIM'
  /reservas:
    post:
      summary: Reserva lugares
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required: [espetaculo, lugares]
              properties:
                espetaculo: {type: integer}
                lugares: {type: integer}
      responses:
        "201": {description: Reserva criada}
        "400": {description: Pedido mal feito}
        "404": {description: Esse espetáculo não existe}
        "409": {description: Não há lugares que cheguem}
FIM
confere
