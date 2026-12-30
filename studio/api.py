"""Read-only local scoring service for the portfolio. No credentials required."""
import json
import math
import struct
from pathlib import Path

from fastapi import Body, FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator

BASE = Path(__file__).resolve().parent


def data(name):
    return json.loads((BASE / 'reports' / f'{name}.json').read_text(encoding='utf-8'))


model = data('model')
states = set("AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split())
app = FastAPI(
    title='DeliveryIQ',
    version='1.1',
    description='Rank orders by historical delivery risk. Scores are uncalibrated.',
)


class Basket(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False, strict=True)
    origin: str = Field(description="First seller state alphabetically")
    destination: str = Field(description="Buyer state")
    days: int = Field(ge=1, le=365, description="Calendar days until promised delivery")
    items: int = Field(ge=1, le=500)
    merchants: int = Field(ge=1, le=500)
    amount: float = Field(ge=0, le=1e7, description="Item subtotal in Brazilian reais")
    freight: float = Field(ge=0, le=1e7, description="Freight in Brazilian reais")
    weekday: int = Field(ge=0, le=6, description="Monday equals 0")
    multi_state: bool = Field(default=False, description="Sellers span multiple states")

    @model_validator(mode='after')
    def check(self):
        if self.origin not in states or self.destination not in states:
            raise ValueError('Use Brazilian state abbreviations')
        if self.merchants > self.items or (self.multi_state and self.merchants < 2):
            raise ValueError('Inconsistent seller count')
        return self


class Prediction(BaseModel):
    ranking_score: float
    comparison_boost: float
    intercept: float
    log_odds_contributions: dict[str, float]
    warning: str


class RankedOrder(BaseModel):
    index: int
    score: float


def features(b):
    row = b.model_dump()
    row['local'] = int(b.origin == b.destination and not b.multi_state)
    return [
        int(key[3:] == b.destination) if key.startswith('to_') else
        int(key[5:] == b.origin) if key.startswith('from_') else row[key]
        for key in model['names']
    ]


def sigmoid(x):
    # Evaluate the smaller exponential to avoid overflow at the input bounds.
    z = math.exp(-abs(x))
    return 1 / (1 + z) if x >= 0 else z / (1 + z)


def logistic(x):
    lr = model['logit']
    contributions = {
        key: (v - mu) * w / s
        for key, v, mu, w, s in zip(
            model['names'], x, lr['means'], lr['coef'], lr['scale'], strict=True
        )
    }
    return lr['intercept'] + sum(contributions.values()), contributions


def score(b):
    x = features(b)
    logit, contributions = logistic(x)
    boost = model['base']
    # Match scikit-learn's float32 inputs at the saved tree split boundaries.
    xf = struct.unpack('f' * len(x), struct.pack('f' * len(x), *x))
    for tree in model['trees']:
        i = 0
        while tree[i][0] >= 0:
            j, threshold, left, right, _ = tree[i]
            i = left if xf[j] <= threshold else right
        boost += tree[i][-1]
    return dict(
        ranking_score=sigmoid(logit),
        comparison_boost=sigmoid(boost),
        intercept=model['logit']['intercept'],
        log_odds_contributions=contributions,
        warning='Use for ranking in this retrospective study. Uncalibrated for live decisions.',
    )


@app.get('/', response_class=FileResponse)
def index():
    # A clean clone includes the public page. Locally rebuilt editions are optional.
    for page in (BASE / 'Project_Studio.html', BASE / 'Studio_Public.html',
                 BASE.parent / 'web' / 'studio.html'):
        if page.is_file():
            return FileResponse(page, media_type='text/html')
    from fastapi import HTTPException
    raise HTTPException(status_code=404, detail="Run python build.py --public in studio/")


@app.get('/health')
def health():
    return {'status': 'ok', 'version': app.version}


@app.get('/monitor')
def metrics():
    return data('delivery')


@app.post('/score', response_model=Prediction)
def predict(b: Basket):
    """Explain a logistic ranking score and return a boosting comparison."""
    return score(b)


@app.post('/rank', response_model=list[RankedOrder])
def rank(batch: list[Basket] = Body(min_length=1, max_length=250)):
    """Rank by decreasing log odds. Exact ties preserve the original input order."""
    logits = [logistic(features(b))[0] for b in batch]
    order = sorted(range(len(batch)), key=logits.__getitem__, reverse=True)
    return [{'index': i, 'score': sigmoid(logits[i])} for i in order]
