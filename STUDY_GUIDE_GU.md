# StockFlow — ગુજરાતી અભ્યાસ માર્ગદર્શિકા

આ project સૌપ્રથમ Python નો અભ્યાસ કરવા માટે બનાવ્યો છે. Interview પહેલાં દરેક function જાતે વાંચો અને બદલીને જુઓ.

## Laravel થી Python સમજવું

| Laravel / PHP | અહીં Python / FastAPI |
| --- | --- |
| Route::get / Route::post | @app.get / @app.post |
| Form Request | Pydantic BaseModel |
| DB::transaction | SQLite connection transaction |
| .env config | os.getenv |
| PHPUnit | unittest + TestClient |

1. app/main.py માં ProductCreate અને Movement classes વાંચો. Field input ને validate કરે છે.
2. create_app() માં database path આપે છે; lifespan database tables બનાવે છે.
3. API product બનાવતી વખતે initial stock ની ledger entry પણ લખે છે.
4. Stock OUT માં BEGIN IMMEDIATE transaction બીજા concurrent update ની સામે balance સુરક્ષિત રાખે છે.
5. app/static/app.js નો fetch() REST endpoint call કરે છે.
6. Swagger UI (/docs) માં JSON body થી endpoints ચલાવો.
7. tests/test_api.py માં temporary database, assertion અને HTTP status code જુઓ.

અભ્યાસ માટે product edit, pagination અથવા CSV export પોતાની રીતે implement કરો. Portfolio માં AI-assisted implementation તરીકે પારદર્શક રીતે રજૂ કરો.
