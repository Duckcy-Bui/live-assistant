"""L-48: giá và khả năng chọn model; chỉ stat key, không đọc key hoặc gọi API."""
from pathlib import Path
import stat

from .costs import estimate
from .providers import Usage


MODELS = (
    ('claude-haiku-4-5-20251001', 'Haiku 4.5'),
    ('claude-sonnet-5-5', 'Sonnet 5.5'),
    ('claude-haiku-5-5', 'Haiku 5.5'),
)
ESTIMATE_INPUT_TOKENS = 2500


def key_file_present(path):
    try:
        info = Path(path).expanduser().stat()
        return stat.S_ISREG(info.st_mode) and info.st_size > 0
    except (OSError, ValueError, TypeError):
        return False


class ModelCatalog:
    def __init__(self, rates, key_paths, *, output_tokens=160, credit_to_vnd=3250,
                 key_present=key_file_present):
        self.rates = {name: dict(rate) for name, rate in rates.items()}
        self.key_paths = dict(key_paths)
        self.output_tokens, self.credit_to_vnd = output_tokens, credit_to_vnd
        self.key_present = key_present

    def rows(self):
        rows = []
        for model, name in MODELS:
            price = None
            try:
                rate = self.rates[model]
                value = estimate(Usage(ESTIMATE_INPUT_TOKENS, self.output_tokens), rate,
                    adjustment=rate.get('adjustment', 1), credit_to_vnd=self.credit_to_vnd)
                if value is not None: price = float(value['vnd'])
            except (KeyError, ValueError, TypeError, ArithmeticError):
                pass
            path = self.key_paths.get(model)
            reason = ('no_price' if price is None else
                      'no_key' if path is None or not self.key_present(path) else None)
            rows.append({'id': model, 'name': name, 'available': reason is None,
                         'reason': reason, 'est_vnd_per_turn': price})
        return rows

    def available(self, model):
        return any(row['id'] == model and row['available'] for row in self.rows())


def fallback_catalog_row(target, output_tokens):
    """Tên do binding xác nhận; không cho chọn backup làm model chính qua settings."""
    price = estimate(Usage(ESTIMATE_INPUT_TOKENS, output_tokens), target.rate,
                     adjustment=target.rate.get('adjustment', 1), credit_to_vnd=target.credit_to_vnd)
    return {'id': target.model, 'name': target.model_name, 'available': False,
            'reason': 'fallback_only', 'est_vnd_per_turn': float(price['vnd']) if price else None}
