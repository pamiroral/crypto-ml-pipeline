from binance.client import Client as bnb_client
from datetime import datetime
import pandas as pd


def format_binance(data):
    columns = ['open_time', 'open', 'high', 'low', 'close', 'volume', 'close_time', 'quote_volume',
               'num_trades', 'taker_base_volume', 'taker_quote_volume', 'ignore']

    data = pd.DataFrame(data, columns=columns)

    # Convert from POSIX timestamp (number of millisecond since jan 1, 1970)
    data['open_time'] = data['open_time'].map(lambda x: datetime.fromtimestamp(x / 1000))
    data['close_time'] = data['close_time'].map(lambda x: datetime.fromtimestamp(x / 1000))
    return data