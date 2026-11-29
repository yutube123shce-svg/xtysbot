# -*- coding: utf-8 -*-
"""
xtys — Telegram-бот + 3D Minecraft Liquid Glass Mini App
- Полное оформление в стиле Minecraft (Deepslate / Obsidian, Emerald 3D-кнопки, XP-орбы,
  летающие изометрические блоки, пиксельные SVG-иконки, звуки кликов и XP-сфер).
- Шрифты: Silkscreen (пиксельный) + Unbounded + SF Pro Display.
- Разделы: 📱 На телефон / 💻 Компьютер -> ⚙️ Конфиги, 🎨 Ресурспаки, ⚔️ Моды.
- Выдача «Фото + Файл» в ЛС + оценка от 1 до 5 звёзд + фильтры (Категория, Рейтинг, Автор).
- Админ-панель (/admin) с загрузкой файлов, ОП по платформам и настройкой аккаунта поддержки.

Запускается одним файлом: просто откройте двойным кликом.
"""

import os
import re
import sys
import json
import time
import zlib
import math
import base64
import socket
import struct
import sqlite3
import threading
import subprocess
import traceback
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(SCRIPT_DIR)

# ==========================================
#   НАСТРОЙКИ БОТА
# ==========================================
BOT_TOKEN = "9125026974:AAECv7zIw3SEIBY-xjqoPhVaOlOARiA22Hs"

# Можно указать свой Telegram ID заранее (например, 123456789).
# Если оставить 0 — первый пользователь, который напишет боту /start, автоматически станет Главным Админом.
SUPER_ADMIN_ID = 0

# Локальный прокси при необходимости (например, "socks5h://127.0.0.1:10808")
PROXY_URL = ""

CUSTOM_WEBAPP_URL = ""
LOCAL_PORT = 8080

DB_PATH = os.path.join(SCRIPT_DIR, "xtys_vault.db")
ACTIVE_WEBAPP_URL = CUSTOM_WEBAPP_URL.strip()

FILTER_CATEGORIES = [
    "FPS Boost",
    "Anarchy",
    "Survival",
    "PvP",
    "Vanilla+",
    "Event",
]

XTYS_LOGO_B64 = "iVBORw0KGgoAAAANSUhEUgAAAIAAAACACAYAAADDPmHLAAAoK0lEQVR42u19d1xUx97+M+ecrSwLLE2agCIdRCB2XRB7i4kuaoxGE6+mm5ieGFdMrum9XU0vN4mQxBh9TTMBrBhjAWQp0ov0un33nDO/P4B7c9/fffPJvbGh+/zDfnb57J6Zeeb5lpnvDOCCCy644IILLrjgggsXCMTVLhdcg381wtfXVwXA8wrrNGbgr8dvXg/phlywWcIwDPXy8pk5MPjkChl8MTAwcIxGo5kGgA5lElzoB2daW1vNSne1eXh4xDwA4hCfMQwAcfz48UFSuepmAD8NvE9dBPj3EAAQIjp+5lguMyUlxQPQD1VTQADglVdekVmtjnfsVtv7XV1dfQPvuwjwf0KnYxobG60ixSFWqtoMZIk6nW6oqQDRarUsIRC/+GrXpxaL+WBzc/1JrVbLDaiaC7/XeZRSAkA+dpy2fMWKm8b380LHDpUGpKSkSABg9pwFz8bEJv4y1J7/0ioAQNPS0lgAto7u3vd7+izvUUqZoRIV6PV67sSJE841a29b1dXV+YDZZF0GgOTkxFLX3P7PVUA1bVamOfOGW18Y7NzL+aEHZ/k99z8yafrMuTQuLmkDAAxIvwv/CbTa/sFO1mY+vWrdo/Tmm28dczlL6eBz3Xbbhph5C5Z0jx0/sYBSygy8f8UkgS6aM5afnyUCIIaiM286zB0Wnsg+0ur0qtjYWArQy6pD9Xo988UXXwjz52t9eozmXXabWT0ibPg6Qog41MO+y2JWjZs4/YNlN66lq265553LzRRQSsmAjyJdt/7+n5boVtGZM2dvvZIcv9/iojbIEBfHwGCAg+fa/Xw1q2RSWWps4tTaN1596pRer+fy8/MvdUhFDIY4JjMznj68+dWP3NyVC2uqDMWLF9+2OiUlUnjzzTddM/88JVTI1PS5xzKXrRHX37WtZ+nSu0YOSu+lfLB167ZLAOC1Tw8/+/nXBXTx4kxxxU3r5vXP/mzWNXTnxRns96DDI5PWrlz1F3rtdSvo5iffPhmQMl85IL2XxB/Q5+ZyAPDp/xx56mBhF73/oSfE++67fxfDMMjOvnIH/6LPuPz8fAEAaipOf9nZ3dsskzB8UdGRMbdeP/81Qoioz8296J2t1+u5rPR0/v5Hn1psaqp56NDeT4Sk+JHW5cuXPSKKIikpKXFJ/4VwBiPixr266bG/0pEjo81z5i2njz7+yj0X2ykc/K2Va26b/tiDD9s3PbTJ8cSmR2lt+Zk3BpxCl/RfAAawAKDwHpE6f8Fi/rmn33DKlZ6ORdfdIK5Zu2n+b/MGF2Pw16+/c2ymbmnvc9uediYlXcO/9erLtRv1z/tcSpN0VTiDlFISHpl49N33d9JZs5fapVIpr8u8yTRz3g0pFzrsGvzurVu3Rl17re7c1scfp/HxcdaVa26l73yya+XlFp5esc5gaETyPatWr6df7znk8NL4OoYPD6WLrltRGxw8KoghDIDzHxkMDr5erx8xc/a8mpUr1tIbly2zxo4eT9/9+IsjAJjs7KtD+i9Z2JWfnyYCwNgJM74qNlRYNF7u3EOPbGXq6+sc5r6O0HkLMr8WqejGsk+K55MEOp2OzcnJEdauXRt+utDwfUdbZ1h0VITjux/3c4uWrKTVTZ0PAhBzkOOapRfBBWMIIRg7ee4PL7z0Du01Ucck7UJh5IiR9uwvf6YPPvjkjwDkAwtJzPlSHa1WG3br7fdUhIaNotcvWuJISUl1zJl/A31Y//p3AK7osO+yUYD+gchjKKWgIs3Jyz8I3mGhmx9/CJ6+Ydy56kLH45sfnP7o4898TAjhKKV/au/dQKaRnzdv3oiMjAX7Dx44OEoqYRwNTY2s0WQngSHRYpnh8JOEEOTkuGb/RSXg7Nlrg1PHpRt3Zu8RC0+X81lPvSm89la2QCm185TSBx7c8jUAlmXZ/4q0g87c7GmzY998693a6TPmUHd3tT0sbKQQHZNgX7N+E71+6W27+03E1ZXxu9SNpYCeqap6qTc4JCK9z2QeGRgSKRg7apjAsEicOprH2Iw9zhkLl8b1dXaOPnHy+NcMwziXLFnCGgyGP5KcIbm5udyaNWv4G264aVLy2An79u3bG/TT/u+cw0NHcmarHfc+/ipYhQY1Z3LX1tRUNcTGgvmD3+3C+YwG5l+79P65c6+lb76dY3/uhTeFrM3bBK12hjA5JZ6/ftUGe9bLX9DZGdPzAQSSPxCi6fV6ZnDn0caNDyx9+tnXLJOnTqMAHMOHhwkSqVp4/fX3HJRS+siz738zkPRhrrb+v+QNTkvrjwYUbu775TKZeLasiFV5+NGqmmqMSRqDpl6eFHz/GZf99hMOd7/IqTNmLjjMcu4TsrKyeEopGZBs8tuB1+tzuaysLJEQIm7b9twzI8IiPs/+/CPZoQM/84HBw9muri54eymROiWNOVlaj31/3/4MIQSZmZlXXdLnkic6BgYK1SqmZLJfVGVDbVXk+ElpvFLtQUpLDbhmdDJ+zP0Rwe4+7IRr4hy8PSJszZpbcotPH3uMEPICAAEg0OtFZssW0P5NG1ni229/GNPX1/Oasbcv46+vvcg3NzeT8OHBTEREPHIP5SE+LlwoPHVS0tvR/EthYcFRSilDCBFcCnAJsHPnTvbEjh3O8LCA4+BtsFrMYkrKNSirrEDF2TLMnzsXrNyLNDWdY/OPHHVaLSZJa0vn8xs2PPLj08+/NQOgiqwsIhJC6Evv7wp7772Ptv7667Fje/bszXju+Wcczc3NTHBQEFm5+g4kJqfC21MJi01AfekJVJQVvgtCxC1btlx18n9ZKAAAlJSUEAAwGnuPCVRYYThzCjfcuIo6rCbSI4ooLi5CdEw8jEYn8fD0ZnIPHadhw0c5CW+eXne2bPoU7byKlGvGN8ybNc3d2HEu5rNvDrrXVZ+FTCpxcjIFlxQZhRmzFyNprBan9n+EyKhE2t3Tw9U0NneWl9V8BUqRlZUlXI0EuCxCHj8/P2IwGGhweDRrsVhubqqvxMoVK0hO9mekz2iERCrHmeJTGDEiBGPGjCNU5MHASRhOKvgHjaDXLrze97oFc0eMjhsRBMrJIqKTnelTpoBQhkkcnYzU8VOojbiRUA0HIgE6eqyCyWziCIS9Bw/8+JFOp2MNBoPoIsAlgsFgAACca2gVAnw163rNDkVSXBQtLComxSUGBAUEgpPI6C+/HCbNTbVIuWYSGRWTRBiJGyOCkp6+PqGhqUWobuilcYnxNDEukIkYFUIMFfUoKDhMf/31COSsiHFTJpJdB0qhtPeI1Q0trEImfaG2tqrQ19eXqauruyoJcFnZvY6O+i6eSDqmTp2GL775nsbGp0I7dSY6Otrg7e0LuUyOKZPS0dvTjMO53yDA1wOhw0OgUnkwKpUHO2FsDOOr4QgP4POvDuDjv39Cjx7NJcVFp0mQvxqf/1wKibGR1rd1SXy83AWFwr8AAM0fiERcPsAlTAhRSgkhxD7Mb1gjK1hGqDS+tK7sFAKG+ZCzlSzleTvxHRaEyupybHvySez8ah+2v/kcRielIiY6Bgp3EYcP/oDq6lZYqDuKTx2Hqa8H4SNj4OUmgSwohXz6zAtYMyea1hM3olCi9XhtfcNAKEJdBLj0IACoSuVmNolqRKkJPis4gj6rQP29PWA2m6lG44MTp4vI+AljET86Beca6vBTbi7cVW5gGBZ2h0DVai8EBoeSpITRiBgRQqwWG7w0KuQdOAhz8y+w0kRolCKU6oDW9u++MROGwcA6w1WJy8kEUEIILBaTMjlhFD74bBfaOtrh5ekDLy9vaLy8YTKbSGJCEvyDhuOXY0fQeK4JLENhNpvQ19cD3mEGqJ34BwbgzJmTtODoAYBlIIgs6gpzQQhBY1MrvIYFoLe3wwFCqCiKV/WOn8uFAGTLli2EUuo2btzEUQ21VfANimSmZSzCdG0GZByLYf7+BISlAODj4w+JRAKGEAiCSFmWg0qlRmDQcBIdk4D2cw20u7sTXl6eGD9pIvp6O2EztsHDyw/nmpvQ1FQLh0P0vekmvZwQQnEVb/u65CZgoBaAy8rKcrz82rvpnu6KwIIjZ/lHN65n6uobsG/fHixYvBxuak9UvvocEUUe3t5+/X4DAIZhodH4ULlCAZlMQSoqymAydoFlpaCUR0RYCI7mCXBz94bQ3QY3N3em/VyDoJ2aHurrp4kD9Kd0OgPJyckRXAS4MHb9N691RKcDYmNjSVpaGtLT0/msrCwRgEOvfzK1s7X+zarSPvFwwUGUlJyETMJg9JhUbLz7Fnz892wIPA+Ok4BhOUTFjMGZol8ox7HEZOqDydQHSkUqCAJhWRaCYIdUwlLCSEhXrwlBw7zBSWRQa/zQ02MWHU5BUtfcdR9B1g23357LAWCvRhJcaALQf32dg8G9FllZWWBYCR7960tx7XVnb/z55/13yWTubhHhYTylImMor0BoWBhWrbkF7W1t+OjDD8EwBB5qNUoMZ5A4ZgqRyRU48Us+ZVmWENLPNY7jRFCA4Rj09RlJe+s5hI4YiZJTh6HR+GLOrNmw8RKW4Xt5icpneeq4GWfT09P1A6EIm5OTg8zMTBFXSQHo+SYAiYiIkAYFBQn5+fk8ACAlRXINw6jr6lo9OIXaPzIiLHDkqPigkLBRMU4nn3qurnp0Y02NxGQTMW/OLD559Eimq68bwSGhNDllLGlp78N77z9FrTYnRkXFEptDoEaTCdWlBeT29RvJ556eOHTwB8oQAoZlIfA8KAAiUoiU0u9++AEjopPJqeMH0NNnwkvPP4noqChkZt7I3PKXZbyPxn1zbu6YuOPHj2wlhBT9Ji69Kshwvp0f+bBhwWkhoSGpAcOCxnlrPCJFSn0UCqXMzU1J1O4eSh9vbwQGhUCpcoPDboNUwlHCcE4QhhVFSjiWBSiPgMAQyJUqFJ+pgNlsgslkQnPzOZQaitHUWEubGqqhu24hmTpzGd5560UcOnpQ7O1uh1QqgyiIEEQBVBQBgEybl0lspj6YejtQVXUWdrsNvj5BeHrbVixfsVSoOG2QtHQ029qM+NJQfPrjVlF++M2sO02DjcrOzmYH1ivErP6cAXUR4Heg1Wo5ibt7oI9KlWS3O7U9vcZpDMMk2a0mdHf3wt/fzxobG0vmzl/ExcTEEE+1griplJBIuH8EJlY7YCirRUiQLzzUMtQ3deN0YQlKDcUwnDlN6+qq0NXehDvv3EicIofvv/sWlVVltL72LCgVKQEBCIEgCEQuVyAkNIKwDODp6QWHw4GuzjYQVkmj48Zj+dyJYkKELzdy9ERScbYU+fn5NVKlxz6Fm+prd3dFQWZmpum37RskhMFgoDk5OUNaIcgF+s7/r0NWrlw5RipXLZBI3ZY5rdaYhuYWNNQ3OkfHxhG1lzfT3FILXz9/hIWGIDAwCAqFG1RqDVJSkhE0TIWubgvKz9ajxFCKosITtLysGI2N9WAFO+65fwv5encOqqrOUlGkaGs9B6OxD06nA4QMhAsAZDI58fDwgL9/AHy8/bBo3ixM1E6HzSmipd1IvSR9ImEZUlBwnDt5+jRYiRxeGnWd2t3rGBXpgT5T99EdO3aUAbD8S4MJwebNm7m8PCAtbWipxIWMf4lOp2Pa2trIP/wBADWUyov37L/WDvlGTwUZW3CsEKWlJc7vv/uCDQ4Jw7jxk9DV2YWS4hMYP24slGpPxMZEYfacRTBZnTh96jQqyg20rLwE9bVVqK+vQ7C/D7n11rvw9PPPUbOxG4TlAFA4nTysFjOxWq2UUhED28vBsQyVyhSYPWM6WX7jSminTIGvvx8AoM9ow/GjB8Ttb7wiHD1Vxnp4qDl/Xx8Eh4RDrVZTjpPUCYLjhN1uPWLq6fz1l5MnSysrK9v/j/CWycvLQ1pa2mVLiouWABnskKysrEEyMPsOVqz5cU/O1krD6cC2zk5ndWUJq1KpEJ+QirMVZyCTSuEXEIIyQzFkcimWLl+DqOhE1NZU0srKMtTWVKL5XCM6O1sxeUoG4Z08zpw5Sbu7usAyBBQgMqkMvr7+kCsUaG09B4vVDofDASoKVKQi3OQKMiZlHJ0waQqJiQxHQnw8cdhM9NNPP8WxX4vhcNrFEkMpdTjsVO2u5kaOjGBGhofB2z8IcpkMIKRTcFoqRZGeIIT+ynFMIYCzzz33nPHf9UFeHhg/PwPNiY2luAxIcSkyYESv17MDDpW4cNkdgQ1ni14ODIvU9XbWOZubulk3mQytnQ0wG3uowNtJSOgo9PZ2o7XlHBJHpyAtYwEcDiuqK8tpc3Mj7DYLJBIZcVMqwUmlqK+vhcVsgpeXBhJOgp6eTjh5HhzHgVLAYbdDIpUAABbPmw1NaCpOHT8I3m5CYFAwhvlqYHU44OMmwawFC9DcYUJTYx2KiopQXlEh1tRUiz09vRAFykhlUs5N6Qa/Yf5QKBSQSuWQSUiDm0JWyjLkJGG5QpZVnPH19ah66aWXrP/bdIiiyGzZsoUxGAw0NjaWZv1zYYr+nkkdygT4x2/n5uay6enpPADoVt3xhjsr3m6xEWdV5Rm2rqEOGk81GhuqYXfYaWBgCDGZ+tDZ2Um9vDRk7IQ0KN1UtLurHQ67g7S2nIPdbqXDAoIIzwsYm5KMPqMJu7/5Ek67DR6eGtgddljMJoiiCEII4uLiMS4lFaOi4nGyuBTFp46gra0ZVosZUpkCak9PqFVqeGq84e+rQUBAAIYNC4CXty8YTga7U4SJ56hEJqMmi0PkBREMb+Is3W2Mw9INq9kIp90Ok9ks2Hm+gRfEcrud/5VhmZNWU+/ZgoKCGgD/4mCyLAOeF7gdO06QEyd2oLy8nA6eqXAhiHDJc+B6vZ6Ji9tCMjOJsO62x3YrlZ4LT57c71SpfNjgoEB89slboJRShVJJeEGA0+GgNquFcBIpFl63HJ6eGnS0tcBo6oPdbqdWqwWCQMi18+fCYjXj2WefxOjEMbDYnKgoP0PlcjmCAkNJTPRIVNfVo62pDrPnLYHDSWGxWiFXqdDS0ICOjnp0dfeio6MDouDst1kMC1EUwXESKORSBAaFYPSY8Zi3YCGmZcxAsL/bP9IIfUa7aLM7RFNfD6mtreEqzlYzbV096O7qQUdHOyxWh0ggNEqlsjKG0OKezs6iE0V1hpaG49UAevC/jqAlhGDnzp3/iD5+oxZ0SBOgHzoWyBEjIxPDUpKTitXucoWpz0Jbe2zk+C8/gQoCOI6D0+mE1WqhQcHhyJg+i1DCQiF3g0QiQXt7CxgCykqkxN9vGASeYtz48Xhy66Po7mqhGm9/lJw5hcTEZEwYP5mYTX344KN3wbIEESNGIiY+FRlpk/E/h4px4PuvQB0mcCwQFx2JiOSZKK1sph11v1KVFDRk+AgoVD7UJzCchvh7w0lAAvyGISomEj4ab0gZgl0736IVFQb4BMYQjYcnOru6RB6sKJFIYTSaic3Bc0qlQuLh6Y2wkHAkJyeB522i0dTVWN/QVd/U2FzW3tZQUlNVUtjcXFN+6tSp5n832JTSf2dC6BAjQL8SbN26VZw3b8nekWFh837M+9mpULqxxq5z6DaaIZfJ0NbajKjoeBoaHkWcvAAq8ujp6YIoClCrPWlvbzesFjPx8/VDfHwivLwD4KaQ4JOP36N2B0/a25to6PAwEhObgGEaH1jtAna8+zpkUoIVy1ai3Uzp7pz3iEImoSI4SqhDvO+O28GFz2EP/vAF684aERQWB5lcAW9vb3h5e8Jd6Y5h/r4IDPCDp6caUpkMEpkUB37ai9efvR9S1hsOuwOVrb3o7mpBT68RHMdBKpVCqVRBrVbDSxOIqKgEjJuYjrSMNMRFecPuAM5Wt+PXkyWoqzrTa7N011nMvSVOu+VXQphigD+7ffv2ut8ZbGbgMzo0CJCby2Wlpwsvv/rus/VV5fd//9N+x70PP87tzv47mhqbaG1tBRFFEV4aX/j7+cLXzw88z8Nht4DjWEgkUkikSijdNWhprKGzZ85AfNIEUlpWiVJDEU4XngKogPLSQiy6fjlKDEUYmzwBNqsJH/39XYxNnYjS8hJqNvWITidPfbw10qceewizFq/E7t170dXa0FfXae7q6ezs6jX1dkvl8i61Sm1VuGnsmmHBgp+XSpSp1ZBJpUxHa7tot1pF3lwv8SJWtqPXIWnq7GGNRgtntTukNpudczqtEofD6cbzVCpXKDm5VCb38g5UBYUlS1Onz2e9vD253G92sS01JyVWc7dCKmEYQIBcJoW7Wg2WJZDLFW2gQnmv0VTY19NTSKlwmmGY6pycnK4hsxw8iDQAWQB1SpRcc3cvZs9ahLKys5DIvcCx7cTusGN04hhIJCw6OzvQ1dlKzSYTTGYT6e0zQSqT09kZGYRz90BTcyvZrN9EJ06chKkZS+CmDoCHZwPMFiNkCneca6yj7ioV+ftn72BGWjrW3HwXjh45BJvVLEZHx0niYmMxPDS80sq573/yr1sKzrW3G/bu2tUMoAOA7bw7YoRg82aROXFivVxk6pUnjn6vkLv5yto7a2ltYwWViqLE4TBKjDabnPBw4ylVEwIvTw9VIMdJfVmG8eGdzlmAONtqs/WOiIio7evpqTSZTIdtNlv970USl5UJyMrKEielzf/WTSGfLXcLdTZWHWBTUsejtKIMkydOxpHDuVC5yTFFOxMRUYmixsuTEgKmpqKUfPD+W2AJi67uLpidIkaOiKSnTx4lFosRMbHxYBQBKD19EF4aH0TFJNCujmbS1NSEnp4erFy+Am09DsqKRjY5dexxQeCf37z5lb1As+XfD9ZmxmCIIzrdYE1DGtLSgLwBIg8iLy8PABAXF0cB/EvZeWxsLN2yZQsdWMWk/d/d/9lAkPJnvH6VUqlUWSwWMwDjUDABBACdrnvIQ2qtPytQxtdkMguis4cMDxqGuXMX4uChgxg/PllcvXqtyHLgOrudTG1tFWrrasHzAi9Yu+nLLzzFNrR0wmS2ICQkDDEJKXA6rGhurIaH2oPCI5wUH/sRKWPGoa3tHG2sryJjkidDpES4IXMRZxeEQ7u+/GTGd999ZweA3NxcLi8vDwM5f/pHbOqfBKPT6f5lTHJycqDT6RAbG0sNBsM/Pmtra/uX//Pz86OxsbF069at4n+yxfGyIIBOl83m5GSKN96WNd/DTfKNnBD+6NGfGZmEodGjwsjn2V+JLzzxCF1z572SlpYu7Nr1FQoKjrYWFhXa7A6HW0x0tI+bXAaJwovv6uogZwqPEScvUo3GB2Hhowhv66UdNobUNbXC0d0Im8WI2MSxtK7KQLy9fSGRSMWN9z3IFRuKtC8889cDer1empWV5Rziq35/KIHEXR4EAHJyQNvP1d8w/vplaKk8KQIiQ0UBb+3YzqeMSZLOWbwM332fV/zxJ59/8ukn23MBVPr7Jzoyb16mTImLiz99smD12brWVbHRiejt7OIZCcuEhI2kbjKOuqljyI7334e9u98cSqRSABxZMH8Zvt79GQ0ZPoJ98eVXBbuloxUAGUhXD/Ul3z/0/NylZ6ie0el0IoAR2ompC/y8pOKuo4dYCUdpXt7P4uS0hdL1d9xZkb3v8DMb1uo+AeBgmH7ham0twmtPFZkB5ALITUydutvPU7UjLmGs9wcfvOzU+AWy112/AiZRhUlFp1B0yo7h4TGwO6yIiYhFZMIExFSWEo2Hrxjg78E2tTT5lpeXl+t0OuZqOSbmUisA2b59AUsIcT6a9dY9S5fq3LY99ZSjo7OdKJTukgf0b7DaGfNevumWuzd3ln9jZFkWmzZt4gb2EdLfmBCmra2E5OdnfdXb12XImDztf8aOTxvxdfZ7Di+VShIZl0RHRMYiNDwChw8dQEdnO1oaPoeTWmG19MHhphDCoqeyUGimA18fio2NdR0OeTEGX5edzVJKmcceeyKktcPc8dXefHFM6hTrmr9spE88/1nH6Vq6eFAqBg5z/t2BGTxtJHVyxojlq+4yZExfQCMi4+2PPv6ssP6ux/jHs17gU8dOFgDwAPikpHFCesZ8YXhYuGPi9MV0zrwlJwYur7hqCHBJ6wKydTpCCBHvvHPtvX7eSu893+y1TZgwRR4XG1dSUnRiWlIY+XL79u0SCpCs/kWj37Vr+fn5vFar5X499FP1Zx+9NnP4iJjyKVMypMVFJ4WQAD8iiBKsXX0zvLw0AIDmc7XUz38YeIeTTYkJFydOzkhMSJgQ/8/0tIsAF9Dx0zEAhBe2bYvw9fH+y0/5pxyxUdGKhPiY3PvvvUX7+UfPF23fvl2yfv36/8ghy8/P53U6HUsIaXx/x7MzFEq3mpi4MZLe3h5BpVKSqNgEbHvqGSKTySEIPKQSjgYFh6Gquppfs3olt+Da+esJIZTSbJcCXEjcfvvthBBCE8ekbCwpq1cVFPwqjRzutevp9SvnMgzTqdVqufXr1/9XoVhOTo6wZMkSlhDS8M4Hn8222Sx1Gv8giRMyAYTg1vVrcf/GBxAdkwCj0YhhgaGoqT7LcrDSWbOmL6WUeqN/Ne6KNwWXROb0ej2zevVqcf/+k3HjJ0957dvvfpRKYf/45dfXrlrRRp2+JSXMvn37/lSRRv9RbzpWdBzuOHY0/ycfn2GZ1yQnupnNRiEyIpSZPi2duLkHkbOV1USplMFudxAq2IXMpYvdO3usTfPmzDyWm5vLffjhh66bQc+77R84iHnbthd3PfPsG3TVqtsHL49izvcJ4VqtlhtIq46/4aZbTT9+9xN/tqLBebbdItS22oUjBVXCHXc/yN9w4zp+4YKlDofdLh4+cqwMgHRgD6ErIjjPtp8FgFvW3TV7y5ZtdM6chR8B/evaF+rOoH+SQLFgc9ZTgs1JnY//9WV+weJVwsEDJ4Vvvi/gb73rYX71TbfyB37OdfAipdctuWnFACmv6CPjL7YJIHFxcWTy5A2chOv+2VBSePjbb/dk6vV6kp6eTvPz8y9I9q2urk7UarVcfX1lWUdnXzsP5YL0yVP4t17ZxtTVVtBRo6JJSnIKqEjQ3NpFPTTDWbmECduz58t38vLyfrtPz0WAPzsT9+3bJ4wa5fVia2tzwLf79mRQSoX09PQLfgV7XV2dmLJunaRw355jVLC5qzUhU0aNDHW89+7fmNGjE4i3SkZmzNSS6ppGZs+evUJEzOggu914aMUNy6oGDpFyHR/7Zx0/AJg5c+7EjIwZZwICAnwG1jwvZiRCBiV9+Y1rd29/dyedMWuBPSgggP9iV67w+Zc/CrWtFuGWm291bH7idXr73Zt+HDRPV2w27iL+DklMTFRQcK+1t3U+19JSVzqgQBe7JJsZOJBIc9Pauw+Pjh8d9cLTjzpHp05h79m4Ce+9tx3h/u603cpST3c1u2t39qSqslMFA+sDV1z5OHMRCSA2trRMrK+rf+0SDj4AiJmZmQwhpHP3N19mdvcZravXbiDf7/2C1p4txDXXTMS7H7xDQoP9RZPVTkaER97bb550Lhk/DyRwu9QJqN/6IwBwzcQZq//2bg6dP3+hPTwkmM8/UiNMmJQhXJOUIDz86FZ+zoJMe3jkmMT+57/y0sMXcyAoAPOgGlzqhufn5/N6vZ47fuTHDw4dOfC3O+9+SGqxO/nsj1/Gjbfci+KySrTWlgsyqVQql5KHAVCdSwSGjM/xh59n4H4g2da/vnjqnfc+pWEhwx2PP/mmMEU7i/f39eFX3XCjkDRmrHXVqlUjB5zIK8ohdN2KCTBlZWXOn3/66fDsedfdbDb3sa21xSAyLzQ01hFCwPv7+clqq6vIuebmb/38/K6oG0WuegIYDAbafwVNcavJbOkckzxp4fHCYkElYwkFQU11JQkK8KMsK0lITkn+/Msvv+zW6/XMhUpauQhwiUig1eu5/A/e+cUvMDROJecSGhrqeC+NN9PZ0UEsVqswIjxMIViNtKyy+jsA7JVyuLRroeO3SSJKybshIZ6jU7UnTh0/FDo8NFwQeSfT1NRA3ZQycs2YJGNrV3fi/v37Gy4XZ3YoRQGXO6ghM5M0NjZ22ay2Nd4+PrS7s536+PhS/4AQWOzgK6trPXy9vO/vjwh0xKUAVyC0Wi2Xn5/Pj5sw5Zmuro4HI6OSHKIosnaLkVaUFTKjk8cbfbyZ6A8/zG4dqOURXQpwBSE/P1/Q6XSsMXjY41KZsqi+vlbqHxQq+voFkFHRiXxzY70HKwt+ECBUp8se8hPIRYB/YwpycmKpISfHIVOob5axgq2zo5V4+g9HQnIGYzT1iA6zae2KFXcFZ2frxAtxu7mLAJccWaJWq+VOHss9oXKTP8bbOri2nl5BoVAykfFT+XN1BvfAEP87CCE0OzuOuAhwhZoCvV7P5R048CILktvVXC/tNZqExJQpjMlBRcpbb7vuurXBOp1O1OuHbj+6CPA7piArK0skAIwmxzqllPQxgonx0gRiWOQk/lxzs0dEdPR9hBAaFzd0fQEXAX4f4lStlsvP/6HSbHJutpiM7MSJiXT+ohuZrm6L6O3jfdOs69YF9Nc26l19eYWC5A6Upd1yxxsHrGZKjQ7q+MuDO+wbH3iaPv3SFy8C/9zp7FKAK9AU5OXlgVKKbknwI4baRjsnAYlJiCS//HpQ6Gopv2XF2geDdTqIQ3Gl0EWAP2gK7r77bulXL197+KXX39d//UEO5+jsoBKFmi88/rM6LMjvnn5fYOhFBK7FoD8WESA0NJRu2LCB26a/74CjzzxB7SaJskEptLc0MBwRRs+5bt1nG+64qQfAkFopdCnAHzQDOTk54vr1+0VKKdlTYV5bXlHaEeLnxgWEj3bU1depWhtLHhqKKuAiwH9AAiBHSEtLY0lTfmNBYfE93T0dbGzMKBLgO0zoOldx4+vv7A3NzMwcUr6AiwD/uTngp2q1XHO94e+/nC77qM/UIbvxL+vsRlGu2v/tZ48CoAZDnGuR7QrHYB2j58KFi2qXr1glxMQkOLTT5ttu3bA1CkNo7yDnGsv/LiowGAwsgJ6S8ur11GnfV1tXI1hMvfLoiLBHAKw2GAwudb3SMVhbEB455uWAwOEUgG3WrHmOex7Qp4JScr5L3V0+wOXnDwg6nY51WtofCQgOK1Io1dLqyjKJp0LyGAihuiFQSOAiwJ8NDwE0NjZaRVaydsLkaXxXT7fQ19M+7/nn307JzMwULncVcBHgzyInR9Bqtdzpoz8d9/byemLZsjVsU3OnBLBsBQCdq5zoqsBghRH76OPPHr797k103foN4ltvvT8J6L9o0qUAV7gpKCkpoYQQ4fSJE2sTk2KNbR2dqKmpy0L/CeDURYArHFlZWeLOnTvZfft2llpF5X3egeGktb07486NzywkhIha7eV51pCLAOcRmZmZgl6v5+5du+htJ0++NFps0HjK7wPApKVtEV0EuDogUoCca2q8u7m1qcXTQzX5jrsfydy6lREvZ1/AhfOIwdDPzSt42Z33bqYffbq7CP3nDjJwFeNcHRjMEoaOTNi+a+8Bukn/SublHhG4cJ5Dw4EFIfXylbfU7t7zcyUAhUsFri6wDMMA4LQvvbKDPv/KB7cBgF6f61qEu3pMQX/4lzH72tf+9vYn3aGhWrnrDOKrzBQMnkO04f5NZ5/c9mpWvy9AXb7AVRQXsAxDEJOYMu7e+x9u3aDXe14uKuDKA1wU5AhTpkzlSotOHCsrrfpbR3XLw/2Fpdmu/r+aTMFAfoDNmHntp7NnLxo5+L6ra64eMAAQFZWQEBOXdBuuwHMHXfgDSgAASqVyGFyFOVc3CVxwkcAFF1xwwQUXXHDBBRcuPv4fniq1bLKi2OoAAAAASUVORK5CYII="
XTYS_LOGO_BYTES = base64.b64decode(XTYS_LOGO_B64)


# ==========================================
#   АВТОУСТАНОВКА БИБЛИОТЕК
# ==========================================
def ensure_dependencies():
    try:
        import telebot
        from telebot import types, apihelper
    except ImportError:
        print("[!] Устанавливаю pyTelegramBotAPI...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "pip"])
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "pyTelegramBotAPI", "PySocks"])
        import telebot
        from telebot import types, apihelper
        return telebot, types, apihelper

    try:
        import socks  # noqa: F401
    except ImportError:
        try:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", "PySocks"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception:
            pass

    return telebot, types, apihelper


telebot, types, apihelper = ensure_dependencies()
apihelper.CONNECT_TIMEOUT = 25
apihelper.READ_TIMEOUT = 60

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

admin_states = {}
upload_drafts = {}
channel_drafts = {}
broadcast_drafts = {}


# ==========================================
#   ПОДКЛЮЧЕНИЕ К TELEGRAM API
# ==========================================
def is_local_port_open(port, host="127.0.0.1"):
    try:
        with socket.create_connection((host, port), timeout=0.25):
            return True
    except Exception:
        return False


def try_connect_telegram(proxy_url=None):
    if proxy_url:
        apihelper.proxy = {"http": proxy_url, "https": proxy_url}
    else:
        apihelper.proxy = None
    return bot.get_me()


def establish_telegram_connection():
    attempt = 0
    while True:
        attempt += 1
        print(f"[{attempt}] Подключение к Telegram API...")

        if PROXY_URL.strip():
            try:
                return try_connect_telegram(PROXY_URL.strip())
            except Exception as e:
                print(f"[!] Ошибка прокси ({PROXY_URL}): {e}")

        try:
            return try_connect_telegram(None)
        except Exception:
            pass

        sys_proxies = urllib.request.getproxies()
        sys_proxy_url = sys_proxies.get("https") or sys_proxies.get("http")
        if sys_proxy_url:
            try:
                return try_connect_telegram(sys_proxy_url)
            except Exception:
                pass

        candidate_proxies = [
            (10808, "socks5h://127.0.0.1:10808"),
            (10809, "http://127.0.0.1:10809"),
            (7890, "http://127.0.0.1:7890"),
            (2080, "socks5h://127.0.0.1:2080"),
            (2081, "http://127.0.0.1:2081"),
            (1080, "socks5h://127.0.0.1:1080"),
            (10801, "socks5h://127.0.0.1:10801"),
            (8080, "http://127.0.0.1:8080"),
            (9050, "socks5h://127.0.0.1:9050"),
        ]
        for port, p_url in candidate_proxies:
            if is_local_port_open(port):
                try:
                    return try_connect_telegram(p_url)
                except Exception:
                    continue

        print("[!] Нет ответа от api.telegram.org (включите VPN). Повтор через 5 сек...")
        time.sleep(5)


# ==========================================
#   ГЕНЕРАТОР ВОКСЕЛЬНЫХ ПРЕВЬЮ-ЗАГЛУШЕК
# ==========================================
PREVIEW_CACHE = {}


def make_placeholder_png(seed_str, category="rp", width=640, height=480):
    key = f"{seed_str}_{category}_mc"
    if key in PREVIEW_CACHE:
        return PREVIEW_CACHE[key]

    h = zlib.crc32(key.encode("utf-8")) & 0xFFFFFFFF
    raw_rows = []
    block_sz = 32
    for y in range(height):
        row = bytearray([0])
        by = y // block_sz
        py = y % block_sz
        for x in range(width):
            bx = x // block_sz
            px = x % block_sz
            cell_hash = ((bx * 37 + by * 91 + (h & 0xFF)) ^ (h >> 8)) & 0x1F
            # Эффект Minecraft-блока (дёрн сверху, глубинный сланец снизу)
            if by < 3:
                r, g, b = 34 + cell_hash, 128 + cell_hash, 54 + (cell_hash // 2)
            elif by == 3 and (cell_hash % 3 == 0):
                r, g, b = 34 + cell_hash, 120 + cell_hash, 50 + (cell_hash // 2)
            else:
                base = 28 + (cell_hash // 2)
                r, g, b = base, base + 3, base + 7

            # Пиксельная фаска блока
            if px == 0 or py == 0:
                r = min(255, int(r * 1.18))
                g = min(255, int(g * 1.18))
                b = min(255, int(b * 1.18))
            elif px == block_sz - 1 or py == block_sz - 1:
                r = int(r * 0.78)
                g = int(g * 0.78)
                b = int(b * 0.78)

            row.extend([r, g, b])
        raw_rows.append(bytes(row))

    raw_data = b"".join(raw_rows)

    def chunk(ctype, data):
        c = ctype + data
        crc = zlib.crc32(c) & 0xFFFFFFFF
        return struct.pack("!I", len(data)) + c + struct.pack("!I", crc)

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack("!IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw_data, 6))
        + chunk(b"IEND", b"")
    )
    PREVIEW_CACHE[key] = png
    return png


# ==========================================
#   БАЗА ДАННЫХ (SQLite)
# ==========================================
def get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT DEFAULT '',
            first_name TEXT DEFAULT '',
            downloads_count INTEGER DEFAULT 0,
            created_at INTEGER DEFAULT 0
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            user_id INTEGER PRIMARY KEY,
            role TEXT DEFAULT 'admin',
            added_by INTEGER DEFAULT 0,
            created_at INTEGER DEFAULT 0
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT DEFAULT ''
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            platform TEXT DEFAULT 'pc',
            category TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            tags TEXT DEFAULT 'FPS Boost,PvP',
            author_name TEXT DEFAULT 'xtys',
            photo_file_id TEXT DEFAULT '',
            doc_file_id TEXT DEFAULT '',
            file_name TEXT DEFAULT '',
            file_size TEXT DEFAULT '',
            downloads INTEGER DEFAULT 0,
            added_by INTEGER DEFAULT 0,
            created_at INTEGER DEFAULT 0
        )
    """)

    cur.execute("PRAGMA table_info(items)")
    item_cols = [r["name"] for r in cur.fetchall()]
    if "platform" not in item_cols:
        cur.execute("ALTER TABLE items ADD COLUMN platform TEXT DEFAULT 'pc'")
    if "author_name" not in item_cols:
        cur.execute("ALTER TABLE items ADD COLUMN author_name TEXT DEFAULT 'xtys'")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS ratings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            item_id INTEGER NOT NULL,
            stars INTEGER NOT NULL,
            created_at INTEGER DEFAULT 0,
            UNIQUE(user_id, item_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS required_channels (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            platform TEXT DEFAULT 'all',
            chat_id TEXT NOT NULL,
            title TEXT NOT NULL,
            invite_url TEXT NOT NULL,
            created_at INTEGER DEFAULT 0,
            UNIQUE(platform, chat_id)
        )
    """)

    cur.execute("PRAGMA table_info(required_channels)")
    ch_cols = [r["name"] for r in cur.fetchall()]
    if "platform" not in ch_cols:
        cur.execute("ALTER TABLE required_channels ADD COLUMN platform TEXT DEFAULT 'all'")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS download_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            user_name TEXT DEFAULT '',
            item_id INTEGER NOT NULL,
            item_title TEXT NOT NULL,
            category TEXT DEFAULT 'cfg',
            created_at INTEGER DEFAULT 0
        )
    """)

    if SUPER_ADMIN_ID:
        cur.execute(
            "INSERT OR IGNORE INTO admins (user_id, role, added_by, created_at) VALUES (?, 'superadmin', 0, ?)",
            (int(SUPER_ADMIN_ID), int(time.time())),
        )

    conn.commit()
    conn.close()


def get_setting(key, default=""):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT value FROM settings WHERE key = ?", (key,))
    row = cur.fetchone()
    conn.close()
    return row["value"] if row else default


def set_setting(key, value):
    conn = get_db()
    conn.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )
    conn.commit()
    conn.close()


def get_support_url():
    raw = (get_setting("support_url", "") or "").strip()
    if raw:
        if raw.startswith("http://") or raw.startswith("https://") or raw.startswith("tg://"):
            return raw
        return f"https://t.me/{raw.lstrip('@')}"

    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT u.username FROM admins a
        JOIN users u ON u.user_id = a.user_id
        WHERE u.username != ''
        ORDER BY CASE WHEN a.role = 'superadmin' THEN 0 ELSE 1 END, a.created_at ASC
        LIMIT 1
    """)
    row = cur.fetchone()
    conn.close()
    if row and row["username"]:
        return f"https://t.me/{row['username'].lstrip('@')}"
    return ""


def register_user(tg_user):
    user_id = tg_user.id
    username = (tg_user.username or "").strip()
    first_name = (tg_user.first_name or "Игрок").strip()
    now_ts = int(time.time())

    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO users (user_id, username, first_name, downloads_count, created_at)
        VALUES (?, ?, ?, 0, ?)
        ON CONFLICT(user_id) DO UPDATE SET
            username = excluded.username,
            first_name = excluded.first_name
    """, (user_id, username, first_name, now_ts))

    cur.execute("SELECT COUNT(*) AS cnt FROM admins")
    if cur.fetchone()["cnt"] == 0:
        cur.execute(
            "INSERT OR IGNORE INTO admins (user_id, role, added_by, created_at) VALUES (?, 'superadmin', 0, ?)",
            (user_id, now_ts),
        )
        conn.commit()
        conn.close()
        return True

    conn.commit()
    conn.close()
    return False


def is_admin(user_id):
    if SUPER_ADMIN_ID and int(user_id) == int(SUPER_ADMIN_ID):
        return True
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM admins WHERE user_id = ?", (int(user_id),))
    ok = cur.fetchone() is not None
    conn.close()
    return ok


def is_superadmin(user_id):
    if SUPER_ADMIN_ID and int(user_id) == int(SUPER_ADMIN_ID):
        return True
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT role FROM admins WHERE user_id = ?", (int(user_id),))
    row = cur.fetchone()
    conn.close()
    return bool(row and row["role"] == "superadmin")


def add_admin_user(target_user_id, added_by=0):
    conn = get_db()
    conn.execute(
        "INSERT OR IGNORE INTO admins (user_id, role, added_by, created_at) VALUES (?, 'admin', ?, ?)",
        (int(target_user_id), int(added_by), int(time.time())),
    )
    conn.commit()
    conn.close()


def remove_admin_user(target_user_id):
    if is_superadmin(target_user_id):
        return False
    conn = get_db()
    conn.execute("DELETE FROM admins WHERE user_id = ?", (int(target_user_id),))
    conn.commit()
    conn.close()
    return True


def get_admins_list():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT a.user_id, a.role, a.created_at, u.username, u.first_name
        FROM admins a
        LEFT JOIN users u ON u.user_id = a.user_id
        ORDER BY a.created_at ASC
    """)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def find_user_by_username(username):
    clean = username.strip().lstrip("@").lower()
    if not clean:
        return None
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE LOWER(username) = ?", (clean,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


# ==========================================
#   ОЦЕНКИ И РЕЙТИНГ (1–5 ЗВЁЗД)
# ==========================================
def rate_item(user_id, item_id, stars):
    stars_val = max(1, min(5, int(stars)))
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO ratings (user_id, item_id, stars, created_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(user_id, item_id) DO UPDATE SET
            stars = excluded.stars,
            created_at = excluded.created_at
    """, (int(user_id), int(item_id), stars_val, int(time.time())))
    conn.commit()

    cur.execute("SELECT COALESCE(AVG(stars), 0) AS avg_s, COUNT(*) AS cnt FROM ratings WHERE item_id = ?", (int(item_id),))
    row = cur.fetchone()
    conn.close()
    return round(float(row["avg_s"]), 1), int(row["cnt"])


def get_item_rating_stats(item_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT COALESCE(AVG(stars), 0) AS avg_s, COUNT(*) AS cnt FROM ratings WHERE item_id = ?", (int(item_id),))
    row = cur.fetchone()
    conn.close()
    return round(float(row["avg_s"]), 1), int(row["cnt"])


# ==========================================
#   ОБЯЗАТЕЛЬНАЯ ПОДПИСКА ПО РАЗДЕЛАМ
# ==========================================
def get_required_channels(platform=None):
    conn = get_db()
    cur = conn.cursor()
    if platform in ("mobile", "pc"):
        cur.execute("SELECT * FROM required_channels WHERE platform IN ('all', ?) ORDER BY id ASC", (platform,))
    else:
        cur.execute("SELECT * FROM required_channels ORDER BY id ASC")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def add_required_channel(platform, chat_id, title, invite_url):
    plat = platform if platform in ("mobile", "pc", "all") else "all"
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM required_channels WHERE platform = ? AND chat_id = ?", (plat, str(chat_id).strip()))
    cur.execute("""
        INSERT INTO required_channels (platform, chat_id, title, invite_url, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (plat, str(chat_id).strip(), title.strip(), invite_url.strip(), int(time.time())))
    conn.commit()
    conn.close()


def remove_required_channel(row_id):
    conn = get_db()
    conn.execute("DELETE FROM required_channels WHERE id = ?", (int(row_id),))
    conn.commit()
    conn.close()


def check_user_subscriptions(user_id, item_platform="pc"):
    if not user_id or is_admin(user_id):
        return []

    channels = get_required_channels(item_platform)
    if not channels:
        return []

    missing = []
    seen_chats = set()
    for ch in channels:
        if ch["chat_id"] in seen_chats:
            continue
        seen_chats.add(ch["chat_id"])

        target_chat = ch["chat_id"]
        if str(target_chat).lstrip("-").isdigit():
            target_chat = int(target_chat)
        try:
            member = bot.get_chat_member(target_chat, int(user_id))
            status = getattr(member, "status", "left")
            if status in ("left", "kicked"):
                missing.append(ch)
        except Exception:
            missing.append(ch)

    return missing


def format_file_size(num_bytes):
    if not num_bytes:
        return "ZIP"
    size = float(num_bytes)
    for unit in ["Б", "КБ", "МБ", "ГБ"]:
        if size < 1024.0:
            if unit in ("Б", "КБ"):
                return f"{int(round(size))} {unit}"
            return f"{size:.1f} {unit}".replace(".", ",")
        size /= 1024.0
    return f"{size:.1f} ТБ"


def platform_label(platform):
    if platform == "mobile":
        return "📱 На телефон (Bedrock)"
    if platform == "pc":
        return "💻 Компьютер (Java)"
    return "🟩 Все версии"


def category_label(category):
    if category == "cfg":
        return "⚙️ Конфиг"
    if category == "mod":
        return "⚔️ Мод"
    return "🎨 Ресурспак"


def create_pack_item(platform, category, title, description, tags, author_name, photo_file_id, doc_file_id, file_name, file_size, added_by):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO items (platform, category, title, description, tags, author_name, photo_file_id, doc_file_id, file_name, file_size, downloads, added_by, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
    """, (
        platform if platform in ("mobile", "pc") else "pc",
        category if category in ("cfg", "rp", "mod") else "rp",
        title,
        description,
        tags,
        author_name or "xtys",
        photo_file_id,
        doc_file_id,
        file_name,
        file_size,
        int(added_by),
        int(time.time()),
    ))
    new_id = cur.lastrowid
    conn.commit()
    conn.close()
    return new_id


def get_item_by_id(item_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM items WHERE id = ?", (int(item_id),))
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    avg_r, cnt_r = get_item_rating_stats(d["id"])
    d["rating_avg"] = avg_r
    d["rating_count"] = cnt_r
    return d


def get_items_filtered(platform=None, category=None, viewer_user_id=0):
    conn = get_db()
    cur = conn.cursor()

    where = []
    params = []
    if platform in ("mobile", "pc"):
        where.append("i.platform = ?")
        params.append(platform)
    if category in ("cfg", "rp", "mod"):
        where.append("i.category = ?")
        params.append(category)

    where_sql = ("WHERE " + " AND ".join(where)) if where else ""

    cur.execute(f"""
        SELECT i.*,
               ROUND(COALESCE(AVG(r.stars), 0), 1) AS rating_avg,
               COUNT(r.id) AS rating_count
        FROM items i
        LEFT JOIN ratings r ON r.item_id = i.id
        {where_sql}
        GROUP BY i.id
        ORDER BY i.id DESC
    """, params)
    rows = [dict(r) for r in cur.fetchall()]

    user_votes = {}
    if viewer_user_id:
        cur.execute("SELECT item_id, stars FROM ratings WHERE user_id = ?", (int(viewer_user_id),))
        for vr in cur.fetchall():
            user_votes[vr["item_id"]] = vr["stars"]

    for item in rows:
        item["user_rating"] = user_votes.get(item["id"], 0)
        if not item.get("platform"):
            item["platform"] = "pc"
        if not item.get("author_name"):
            item["author_name"] = "xtys"

    conn.close()
    return rows


def delete_item_by_id(item_id):
    conn = get_db()
    conn.execute("DELETE FROM items WHERE id = ?", (int(item_id),))
    conn.execute("DELETE FROM ratings WHERE item_id = ?", (int(item_id),))
    conn.commit()
    conn.close()


def escape_html(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ==========================================
#   ОТПРАВКА «ФОТО + ФАЙЛ» + ОЦЕНКА 1–5 В ЛС
# ==========================================
def build_rating_keyboard(item_id):
    ikb = types.InlineKeyboardMarkup()
    ikb.row(
        types.InlineKeyboardButton("⭐ 1", callback_data=f"rate:{item_id}:1"),
        types.InlineKeyboardButton("⭐ 2", callback_data=f"rate:{item_id}:2"),
        types.InlineKeyboardButton("⭐ 3", callback_data=f"rate:{item_id}:3"),
        types.InlineKeyboardButton("⭐ 4", callback_data=f"rate:{item_id}:4"),
        types.InlineKeyboardButton("⭐ 5", callback_data=f"rate:{item_id}:5"),
    )
    return ikb


def deliver_item_to_user_dm(target_chat_id, item_id):
    item = get_item_by_id(item_id)
    if not item:
        return False, "Предмет не найден в сундуке.", []

    missing = check_user_subscriptions(target_chat_id, item.get("platform", "pc"))
    if missing:
        return False, "SUB_REQUIRED", missing

    if not item.get("doc_file_id"):
        return False, "У этой карточки отсутствует прикреплённый архив.", []

    try:
        if item.get("photo_file_id"):
            bot.send_photo(target_chat_id, item["photo_file_id"])

        rating_line = (
            f"★ {item['rating_avg']} ({item['rating_count']})"
            if item["rating_count"] > 0
            else "нет оценок"
        )
        desc_part = f"\n📖 <i>{escape_html(item['description'])}</i>\n" if item.get("description") else "\n"
        caption = (
            f"📦 <b>{escape_html(item['title'])}</b>\n"
            f"• Издание: <b>{platform_label(item.get('platform', 'pc'))}</b> · {category_label(item['category'])}\n"
            f"• Вес архива: <b>💎 {escape_html(item['file_size'])}</b> · Рейтинг: <b>{rating_line}</b>"
            f"{desc_part}\n"
            f"Оцени пак от 1 до 5 звёзд:"
        )
        bot.send_document(
            target_chat_id,
            item["doc_file_id"],
            caption=caption,
            reply_markup=build_rating_keyboard(item_id),
        )

        now_ts = int(time.time())
        conn = get_db()
        cur = conn.cursor()
        cur.execute("UPDATE items SET downloads = downloads + 1 WHERE id = ?", (int(item_id),))
        cur.execute("UPDATE users SET downloads_count = downloads_count + 1 WHERE user_id = ?", (int(target_chat_id),))
        cur.execute("SELECT first_name FROM users WHERE user_id = ?", (int(target_chat_id),))
        u_row = cur.fetchone()
        u_name = u_row["first_name"] if u_row else "Игрок"

        cur.execute(
            "INSERT INTO download_logs (user_id, user_name, item_id, item_title, category, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (int(target_chat_id), u_name, int(item_id), item["title"], item["category"], now_ts),
        )
        conn.commit()
        conn.close()
        return True, "Предмет выдан в ЛС!", []
    except Exception as e:
        err = str(e)
        if "blocked" in err.lower() or "initiate" in err.lower() or "chat not found" in err.lower():
            return False, "Сначала нажми /start в боте, чтобы открыть инвентарь.", []
        return False, f"Ошибка выдачи: {err}", []


# ==========================================
#   HTML/CSS/JS TELEGRAM MINI APP (MINECRAFT 3D EDITION)
# ==========================================
MINI_APP_HTML = r"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>xtys — Minecraft Hub</title>
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Silkscreen:wght@400;700&family=Unbounded:wght@600;700;800&display=swap" rel="stylesheet" />
  <style>
    :root {
      --bg-obsidian: #090b0e;
      --deepslate: #13171e;
      --slot-bg: rgba(20, 24, 32, 0.84);
      --slot-light: rgba(255, 255, 255, 0.16);
      --slot-dark: rgba(0, 0, 0, 0.72);
      --emerald: #17dd62;
      --emerald-top: #6effa3;
      --emerald-shadow: #0b7a35;
      --diamond: #38bdf8;
      --gold: #fbbf24;
      --enchant: #c084fc;
      --text: #ffffff;
      --muted: #9ca3af;
      --font-pixel: "Silkscreen", monospace;
      --font-display: "Unbounded", -apple-system, BlinkMacSystemFont, sans-serif;
      --font-ui: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "Segoe UI", Roboto, sans-serif;
    }

    * {
      box-sizing: border-box;
      -webkit-tap-highlight-color: transparent;
      user-select: none;
    }

    body {
      margin: 0;
      padding: 0;
      font-family: var(--font-ui);
      background-color: var(--bg-obsidian);
      /* Воксельная сетка глубинного сланца (Deepslate) */
      background-image:
        linear-gradient(rgba(255, 255, 255, 0.024) 1px, transparent 1px),
        linear-gradient(90deg, rgba(255, 255, 255, 0.024) 1px, transparent 1px);
      background-size: 24px 24px;
      color: var(--text);
      min-height: 100vh;
      overflow-x: hidden;
      padding-bottom: 44px;
      perspective: 1100px;
      -webkit-font-smoothing: antialiased;
    }

    #mcCanvas {
      position: fixed;
      inset: 0;
      width: 100%;
      height: 100%;
      z-index: 0;
      pointer-events: none;
    }

    .enchant-ambient {
      position: fixed;
      top: -120px;
      left: 50%;
      transform: translateX(-50%);
      width: 480px;
      height: 280px;
      background: radial-gradient(circle, rgba(23, 221, 98, 0.14) 0%, rgba(192, 132, 252, 0.09) 45%, transparent 72%);
      filter: blur(34px);
      z-index: 0;
      pointer-events: none;
    }

    .app-wrap {
      position: relative;
      z-index: 2;
      max-width: 540px;
      margin: 0 auto;
      padding: 12px 14px 28px;
      transform-style: preserve-3d;
    }

    /* ==========================================
       MINECRAFT 3D INVENTORY HOTBAR / NAVBAR
       ========================================== */
    .mc-navbar {
      position: sticky;
      top: 10px;
      z-index: 35;
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 8px 12px;
      border-radius: 14px;
      background: rgba(16, 19, 26, 0.88);
      backdrop-filter: blur(18px);
      -webkit-backdrop-filter: blur(18px);
      border: 2px solid #050608;
      box-shadow:
        inset 0 2px 0 rgba(255, 255, 255, 0.16),
        inset 0 -2px 0 rgba(0, 0, 0, 0.65),
        0 12px 30px rgba(0, 0, 0, 0.85);
      margin-bottom: 18px;
      overflow: hidden;
    }

    .brand-left {
      display: flex;
      align-items: center;
      gap: 10px;
      cursor: pointer;
    }

    /* Слот инвентаря с зачарованной звездой xtys */
    .mc-item-slot {
      position: relative;
      width: 40px;
      height: 40px;
      border-radius: 10px;
      background: #0d1016;
      border: 2px solid #040507;
      box-shadow:
        inset 2px 2px 0 rgba(0, 0, 0, 0.85),
        inset -2px -2px 0 rgba(255, 255, 255, 0.14);
      display: flex;
      align-items: center;
      justify-content: center;
      overflow: hidden;
    }

    /* Эффект зачарования (Enchantment Glint) */
    .mc-item-slot::after {
      content: "";
      position: absolute;
      inset: -50%;
      background: linear-gradient(125deg, transparent 30%, rgba(192, 132, 252, 0.42) 48%, rgba(23, 221, 98, 0.35) 54%, transparent 70%);
      animation: enchantGlint 3.4s linear infinite;
      pointer-events: none;
    }

    @keyframes enchantGlint {
      0% { transform: translateX(-60%) translateY(-20%); }
      100% { transform: translateX(60%) translateY(20%); }
    }

    .mc-item-slot img {
      width: 32px;
      height: 32px;
      object-fit: contain;
      filter: drop-shadow(0 0 6px rgba(255, 255, 255, 0.85));
      animation: itemBob 2.8s ease-in-out infinite;
    }

    @keyframes itemBob {
      0%, 100% { transform: translateY(0px) scale(1); }
      50% { transform: translateY(-2px) scale(1.06); }
    }

    .brand-stack {
      display: flex;
      flex-direction: column;
    }

    .brand-name {
      font-family: var(--font-pixel);
      font-size: 17px;
      font-weight: 700;
      color: #ffffff;
      text-shadow: 2px 2px 0 #000000;
      letter-spacing: 0.5px;
    }

    .brand-ver {
      font-family: var(--font-pixel);
      font-size: 9px;
      color: var(--emerald);
      text-shadow: 1px 1px 0 #000;
    }

    .nav-right {
      display: flex;
      align-items: center;
      gap: 6px;
    }

    .mc-px-ico {
      width: 15px;
      height: 15px;
      image-rendering: pixelated;
      flex-shrink: 0;
      display: inline-block;
      vertical-align: middle;
    }

    .mc-square-btn {
      width: 34px;
      height: 34px;
      border-radius: 9px;
      background: #232834;
      border: 2px solid #050608;
      box-shadow:
        inset 0 2px 0 rgba(255, 255, 255, 0.18),
        inset 0 -2px 0 rgba(0, 0, 0, 0.6);
      color: #fff;
      display: flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
    }

    .mc-square-btn:active {
      transform: translateY(1px);
      box-shadow: inset 2px 2px 0 rgba(0, 0, 0, 0.7);
    }

    .player-tag-pill {
      padding: 7px 11px;
      border-radius: 9px;
      background: #181c24;
      border: 2px solid #050608;
      box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.12);
      font-family: var(--font-pixel);
      font-size: 11px;
      color: #e5e7eb;
      max-width: 115px;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    /* ==========================================
       3D MINECRAFT HERO ПАНЕЛЬ (OBSIDIAN + EMERALD)
       ========================================== */
    .mc-hero-panel {
      position: relative;
      padding: 16px;
      border-radius: 18px;
      background: linear-gradient(180deg, rgba(24, 29, 39, 0.9) 0%, rgba(13, 16, 22, 0.94) 100%);
      backdrop-filter: blur(18px);
      border: 2px solid #050608;
      box-shadow:
        inset 0 2px 0 rgba(255, 255, 255, 0.16),
        inset 0 -3px 0 rgba(0, 0, 0, 0.75),
        0 20px 45px rgba(0, 0, 0, 0.85);
      margin-bottom: 18px;
      transform-style: preserve-3d;
      transition: transform 0.18s ease-out;
    }

    /* Полоска дёрна (Grass Block top border) */
    .mc-hero-panel::before {
      content: "";
      position: absolute;
      top: 0;
      left: 0;
      right: 0;
      height: 4px;
      background: repeating-linear-gradient(
        90deg,
        #17dd62 0px,
        #17dd62 12px,
        #12b850 12px,
        #12b850 24px
      );
      border-radius: 14px 14px 0 0;
    }

    .hero-top-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 8px;
      transform: translateZ(16px);
    }

    .hero-title {
      font-family: var(--font-pixel);
      font-size: 21px;
      font-weight: 700;
      margin: 0;
      color: #ffffff;
      text-shadow: 2px 2px 0 #000000;
    }

    .xp-level-badge {
      padding: 4px 9px;
      border-radius: 8px;
      background: rgba(23, 221, 98, 0.15);
      border: 1px solid rgba(23, 221, 98, 0.45);
      font-family: var(--font-pixel);
      font-size: 11px;
      color: var(--emerald-top);
      text-shadow: 1px 1px 0 #000;
    }

    .hero-sub {
      font-size: 13px;
      line-height: 1.45;
      color: var(--muted);
      margin: 0 0 14px;
      transform: translateZ(10px);
    }

    /* Сундук статистики (3 слота) */
    .mc-stats-row {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 7px;
      margin-bottom: 12px;
      transform: translateZ(14px);
    }

    .mc-stat-slot {
      padding: 10px 6px;
      border-radius: 12px;
      background: #0c0e13;
      border: 2px solid #040507;
      box-shadow:
        inset 2px 2px 0 rgba(0, 0, 0, 0.8),
        inset -1px -1px 0 rgba(255, 255, 255, 0.1);
      text-align: center;
    }

    .stat-num {
      font-family: var(--font-pixel);
      font-size: 14px;
      font-weight: 700;
      color: #ffffff;
      text-shadow: 1px 1px 0 #000;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 5px;
      margin-bottom: 4px;
    }

    .stat-lbl {
      font-size: 10.5px;
      color: var(--muted);
      line-height: 1.25;
    }

    /* 3D Изумрудная кнопка Minecraft */
    .mc-emerald-btn {
      position: relative;
      width: 100%;
      padding: 13px 14px;
      border-radius: 12px;
      border: 2px solid #040605;
      background: linear-gradient(180deg, #22e56b 0%, #14b852 100%);
      box-shadow:
        inset 0 2px 0 var(--emerald-top),
        0 4px 0 var(--emerald-shadow),
        0 10px 22px rgba(23, 221, 98, 0.25);
      color: #041309;
      font-family: var(--font-pixel);
      font-size: 13px;
      font-weight: 700;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
      cursor: pointer;
      transform: translateZ(18px);
      transition: transform 0.1s ease, box-shadow 0.1s ease;
    }

    .mc-emerald-btn:active {
      transform: translateZ(12px) translateY(3px);
      box-shadow:
        inset 0 2px 0 var(--emerald-top),
        0 1px 0 var(--emerald-shadow),
        0 4px 10px rgba(23, 221, 98, 0.2);
    }

    /* Лента последних скачиваний */
    .recent-header {
      display: flex;
      align-items: center;
      gap: 6px;
      font-family: var(--font-pixel);
      font-size: 10.5px;
      color: var(--muted);
      margin: 15px 0 8px;
    }

    .recent-strip {
      display: flex;
      gap: 8px;
      overflow-x: auto;
      padding-bottom: 4px;
      scrollbar-width: none;
    }
    .recent-strip::-webkit-scrollbar { display: none; }

    .recent-chip {
      flex: 0 0 210px;
      display: flex;
      align-items: center;
      gap: 9px;
      padding: 8px 10px;
      border-radius: 12px;
      background: #12161f;
      border: 2px solid #050608;
      box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.1);
      cursor: pointer;
    }

    .recent-thumb {
      width: 36px;
      height: 36px;
      border-radius: 8px;
      object-fit: cover;
      border: 1px solid rgba(255, 255, 255, 0.2);
      flex-shrink: 0;
    }

    /* ==========================================
       КАТАЛОГ И ПЕРЕКЛЮЧАТЕЛИ РАЗДЕЛОВ
       ========================================== */
    .section-title {
      font-family: var(--font-pixel);
      font-size: 18px;
      font-weight: 700;
      margin: 6px 0 6px;
      color: #fff;
      text-shadow: 2px 2px 0 #000;
    }

    .section-desc {
      font-size: 13px;
      color: var(--muted);
      margin: 0 0 14px;
      line-height: 1.4;
    }

    .platform-tabs {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 7px;
      margin-bottom: 10px;
    }

    .platform-btn {
      padding: 10px 6px;
      border-radius: 12px;
      border: 2px solid #050608;
      background: #171b24;
      box-shadow: inset 0 2px 0 rgba(255, 255, 255, 0.1), inset 0 -2px 0 rgba(0, 0, 0, 0.55);
      color: var(--muted);
      font-size: 12px;
      font-weight: 700;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 5px;
      cursor: pointer;
      transition: all 0.15s ease;
    }

    .platform-btn.active {
      background: linear-gradient(180deg, #22e56b 0%, #14b852 100%);
      color: #041309;
      box-shadow: inset 0 2px 0 var(--emerald-top), 0 3px 12px rgba(23, 221, 98, 0.25);
    }

    .cat-pills-bar {
      display: flex;
      align-items: center;
      gap: 5px;
      padding: 5px;
      border-radius: 13px;
      background: #0e1117;
      border: 2px solid #040507;
      box-shadow: inset 2px 2px 0 rgba(0, 0, 0, 0.75);
      margin-bottom: 10px;
      overflow-x: auto;
      scrollbar-width: none;
    }
    .cat-pills-bar::-webkit-scrollbar { display: none; }

    .cat-pill {
      flex: 1;
      padding: 8px 8px;
      border-radius: 9px;
      font-size: 12px;
      font-weight: 700;
      color: var(--muted);
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 5px;
      white-space: nowrap;
      cursor: pointer;
    }

    .cat-pill.active {
      background: #252b38;
      border: 1px solid rgba(255, 255, 255, 0.22);
      color: #fff;
      box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.18);
    }

    .search-wrap {
      position: relative;
      margin-bottom: 10px;
    }

    .search-input {
      width: 100%;
      padding: 12px 14px 12px 38px;
      border-radius: 12px;
      border: 2px solid #040507;
      background: #0e1117;
      box-shadow: inset 2px 2px 0 rgba(0, 0, 0, 0.8);
      color: #fff;
      font-family: var(--font-ui);
      font-size: 13.5px;
      outline: none;
      user-select: text;
    }

    .search-input:focus {
      border-color: var(--emerald);
    }

    .search-ico {
      position: absolute;
      left: 13px;
      top: 50%;
      transform: translateY(-50%);
      color: var(--muted);
      display: flex;
      pointer-events: none;
    }

    .filter-sort-row {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      margin-bottom: 14px;
    }

    .mc-control-btn {
      position: relative;
      padding: 10px 10px;
      border-radius: 12px;
      border: 2px solid #050608;
      background: #191e28;
      box-shadow: inset 0 2px 0 rgba(255, 255, 255, 0.12), inset 0 -2px 0 rgba(0, 0, 0, 0.6);
      color: #f3f4f6;
      font-family: var(--font-ui);
      font-size: 12.5px;
      font-weight: 700;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      cursor: pointer;
    }

    .filter-active-dot {
      width: 8px;
      height: 8px;
      border-radius: 2px;
      background: var(--emerald);
      box-shadow: 0 0 8px var(--emerald);
      display: none;
    }

    /* ==========================================
       3D MINECRAFT КАРТОЧКИ ПРЕДМЕТОВ (2 КОЛОНКИ)
       ========================================== */
    .cards-grid {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 11px;
      perspective: 1000px;
    }

    .pack-card {
      position: relative;
      border-radius: 16px;
      padding: 8px;
      background: linear-gradient(180deg, rgba(25, 30, 40, 0.9) 0%, rgba(14, 17, 24, 0.94) 100%);
      backdrop-filter: blur(18px);
      border: 2px solid #050608;
      box-shadow:
        inset 0 2px 0 rgba(255, 255, 255, 0.14),
        inset 0 -3px 0 rgba(0, 0, 0, 0.72),
        0 14px 28px rgba(0, 0, 0, 0.72);
      display: flex;
      flex-direction: column;
      transform-style: preserve-3d;
      transition: transform 0.16s ease-out;
      animation: cardEntrance 0.35s cubic-bezier(0.22, 1, 0.36, 1) backwards;
      overflow: hidden;
    }

    .pack-card::after {
      content: "";
      position: absolute;
      inset: 0;
      background: radial-gradient(
        circle at var(--glare-x, 50%) var(--glare-y, 20%),
        rgba(192, 132, 252, 0.22) 0%,
        rgba(23, 221, 98, 0.1) 40%,
        transparent 70%
      );
      opacity: 0;
      transition: opacity 0.25s ease;
      pointer-events: none;
    }

    .pack-card:hover::after,
    .pack-card.tilting::after {
      opacity: 1;
    }

    @keyframes cardEntrance {
      from { opacity: 0; transform: translateY(14px) scale(0.96); }
      to { opacity: 1; transform: translateY(0) scale(1); }
    }

    .card-thumb-box {
      position: relative;
      width: 100%;
      aspect-ratio: 1 / 1;
      border-radius: 11px;
      overflow: hidden;
      background: #0a0c10;
      border: 2px solid #040507;
      margin-bottom: 8px;
      transform: translateZ(14px);
    }

    .card-thumb-img {
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }

    .stickers-overlay {
      position: absolute;
      top: 6px;
      left: 6px;
      right: 6px;
      display: flex;
      flex-wrap: wrap;
      gap: 4px;
      pointer-events: none;
    }

    .sticker-pill {
      padding: 2px 6px;
      border-radius: 6px;
      font-family: var(--font-pixel);
      font-size: 8.5px;
      font-weight: 700;
      background: rgba(8, 10, 14, 0.85);
      color: #ffffff;
      border: 1px solid rgba(255, 255, 255, 0.22);
      text-shadow: 1px 1px 0 #000;
    }

    .platform-corner-badge {
      position: absolute;
      bottom: 6px;
      left: 6px;
      padding: 3px 7px;
      border-radius: 6px;
      background: rgba(8, 10, 14, 0.88);
      border: 1px solid rgba(56, 189, 248, 0.45);
      font-family: var(--font-pixel);
      font-size: 8.5px;
      color: var(--diamond);
      text-shadow: 1px 1px 0 #000;
    }

    .card-name {
      font-size: 13.5px;
      font-weight: 700;
      color: #fff;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      margin-bottom: 5px;
      padding: 0 2px;
      transform: translateZ(10px);
    }

    .card-meta-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: 11px;
      padding: 0 2px;
      margin-bottom: 6px;
      transform: translateZ(10px);
    }

    .card-size-emerald {
      font-family: var(--font-pixel);
      font-size: 10px;
      font-weight: 700;
      color: var(--emerald);
      text-shadow: 1px 1px 0 #000;
    }

    .card-rating-btn {
      padding: 2px 6px;
      border-radius: 6px;
      background: rgba(251, 191, 36, 0.14);
      border: 1px solid rgba(251, 191, 36, 0.35);
      color: var(--gold);
      font-family: var(--font-pixel);
      font-size: 9.5px;
      display: inline-flex;
      align-items: center;
      gap: 3px;
      cursor: pointer;
    }

    .card-short-desc {
      font-size: 11.5px;
      color: var(--muted);
      line-height: 1.32;
      padding: 0 2px;
      margin-bottom: 9px;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
      min-height: 30px;
    }

    .card-btn-row {
      margin-top: auto;
      display: flex;
      gap: 6px;
      transform: translateZ(16px);
    }

    .info-sq-btn {
      width: 36px;
      height: 36px;
      border-radius: 10px;
      border: 2px solid #040507;
      background: #232834;
      box-shadow: inset 0 2px 0 rgba(255, 255, 255, 0.15), inset 0 -2px 0 rgba(0, 0, 0, 0.6);
      color: #fff;
      display: flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      flex-shrink: 0;
    }

    .download-mc-btn {
      flex: 1;
      height: 36px;
      border-radius: 10px;
      border: 2px solid #040605;
      background: linear-gradient(180deg, #22e56b 0%, #14b852 100%);
      box-shadow: inset 0 2px 0 var(--emerald-top), 0 3px 0 var(--emerald-shadow);
      color: #041309;
      font-family: var(--font-pixel);
      font-size: 10.5px;
      font-weight: 700;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 4px;
      cursor: pointer;
      transition: transform 0.1s ease, box-shadow 0.1s ease;
    }

    .download-mc-btn:active {
      transform: translateY(2px);
      box-shadow: inset 0 2px 0 var(--emerald-top), 0 1px 0 var(--emerald-shadow);
    }

    .download-mc-btn:disabled {
      opacity: 0.55;
    }

    /* Пиксельные частицы XP при нажатии */
    .xp-spark {
      position: fixed;
      width: 7px;
      height: 7px;
      border-radius: 2px;
      background: var(--emerald);
      border: 1px solid #041309;
      box-shadow: 0 0 10px var(--emerald);
      pointer-events: none;
      z-index: 9999;
      animation: xpFly 0.6s cubic-bezier(0.16, 1, 0.3, 1) forwards;
    }

    @keyframes xpFly {
      0% { transform: translate(-50%, -50%) scale(1.1); opacity: 1; }
      100% { transform: translate(calc(-50% + var(--dx)), calc(-50% + var(--dy))) scale(0); opacity: 0; }
    }

    /* Пагинация */
    .pagination-bar {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      margin: 18px 0 16px;
    }

    .page-btn {
      min-width: 34px;
      height: 34px;
      padding: 0 8px;
      border-radius: 9px;
      border: 2px solid transparent;
      background: #141821;
      color: var(--muted);
      font-family: var(--font-pixel);
      font-size: 11px;
      display: flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
    }

    .page-btn.active {
      background: linear-gradient(180deg, #22e56b 0%, #14b852 100%);
      border-color: #040605;
      color: #041309;
      font-weight: 700;
    }

    /* Нижний блок поддержки (Книга и перо) */
    .support-footer-card {
      padding: 18px 16px;
      border-radius: 18px;
      background: linear-gradient(180deg, rgba(22, 27, 36, 0.9) 0%, rgba(13, 16, 22, 0.95) 100%);
      border: 2px solid #050608;
      box-shadow: inset 0 2px 0 rgba(255, 255, 255, 0.14), 0 14px 30px rgba(0, 0, 0, 0.75);
      text-align: center;
      margin-top: 8px;
    }

    /* Модальные окна */
    .modal-backdrop {
      position: fixed;
      inset: 0;
      z-index: 50;
      background: rgba(0, 0, 0, 0.82);
      backdrop-filter: blur(12px);
      display: none;
      align-items: flex-end;
      justify-content: center;
    }

    .modal-backdrop.open {
      display: flex;
    }

    .modal-sheet {
      width: 100%;
      max-width: 520px;
      max-height: 88vh;
      overflow-y: auto;
      border-radius: 22px 22px 0 0;
      background: #12161f;
      border-top: 3px solid var(--emerald);
      padding: 18px 16px 28px;
      box-shadow: 0 -20px 50px rgba(0, 0, 0, 0.9);
      animation: sheetUp 0.22s ease-out;
    }

    @keyframes sheetUp {
      from { transform: translateY(100%); }
      to { transform: translateY(0); }
    }

    .modal-top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 14px;
    }

    .modal-heading {
      font-family: var(--font-pixel);
      font-weight: 700;
      font-size: 14px;
      color: #fff;
    }

    .filter-sec-title {
      font-family: var(--font-pixel);
      font-size: 11.5px;
      color: var(--emerald);
      margin: 16px 0 10px;
    }

    .toggle-list-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 10px 4px;
      cursor: pointer;
    }

    .toggle-list-label {
      font-size: 14px;
      font-weight: 600;
      color: var(--muted);
    }

    .toggle-list-row.checked .toggle-list-label {
      color: #ffffff;
    }

    .mc-switch {
      position: relative;
      width: 46px;
      height: 26px;
      border-radius: 8px;
      background: #0a0c10;
      border: 2px solid #040507;
      box-shadow: inset 2px 2px 0 rgba(0, 0, 0, 0.8);
      flex-shrink: 0;
    }

    .mc-switch::after {
      content: "";
      position: absolute;
      top: 2px;
      left: 2px;
      width: 18px;
      height: 18px;
      border-radius: 5px;
      background: #4b5563;
      transition: transform 0.2s ease, background 0.2s ease;
    }

    .toggle-list-row.checked .mc-switch::after {
      transform: translateX(20px);
      background: var(--emerald);
      box-shadow: 0 0 10px var(--emerald);
    }

    .rating-stars-icons {
      font-size: 16px;
      letter-spacing: 2px;
      color: var(--gold);
    }

    .star-rating-box {
      padding: 14px;
      border-radius: 14px;
      background: #0c0e13;
      border: 2px solid #040507;
      text-align: center;
      margin-bottom: 14px;
    }

    .stars-picker-row {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 10px;
      margin: 10px 0 6px;
    }

    .star-pick-btn {
      width: 46px;
      height: 46px;
      border-radius: 11px;
      border: 2px solid #040507;
      background: #181c26;
      color: #4b5563;
      font-size: 24px;
      display: flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
    }

    .star-pick-btn.lit {
      background: rgba(251, 191, 36, 0.2);
      border-color: var(--gold);
      color: var(--gold);
      box-shadow: 0 0 14px rgba(251, 191, 36, 0.35);
    }

    .channel-sub-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding: 12px 14px;
      border-radius: 12px;
      background: #181c26;
      border: 2px solid #040507;
      margin-bottom: 8px;
    }

    .sub-link-btn {
      padding: 8px 12px;
      border-radius: 9px;
      background: var(--emerald);
      color: #041309;
      font-family: var(--font-pixel);
      font-size: 10.5px;
      font-weight: 700;
      text-decoration: none;
      white-space: nowrap;
    }

    .toast {
      position: fixed;
      top: 66px;
      left: 50%;
      transform: translateX(-50%) translateY(-14px);
      z-index: 80;
      padding: 10px 18px;
      border-radius: 10px;
      background: var(--emerald);
      border: 2px solid #041309;
      color: #041309;
      font-family: var(--font-pixel);
      font-size: 11.5px;
      font-weight: 700;
      box-shadow: 0 12px 30px rgba(0, 0, 0, 0.7);
      opacity: 0;
      pointer-events: none;
      transition: all 0.22s ease;
      white-space: nowrap;
    }

    .toast.show {
      opacity: 1;
      transform: translateX(-50%) translateY(0);
    }

    .toast.err {
      background: #ef4444;
      color: #fff;
    }
  </style>
</head>
<body>
  <canvas id="mcCanvas"></canvas>
  <div class="enchant-ambient"></div>
  <div id="toast" class="toast">+XP Отправлено в ЛС!</div>

  <div class="app-wrap">
    <!-- Minecraft Hotbar / Navbar -->
    <div class="mc-navbar">
      <div class="brand-left" onclick="SoundFX.playTap(); resetAllFilters()">
        <div class="mc-item-slot">
          <img src="/api/logo.png" alt="xtys" />
        </div>
        <div class="brand-stack">
          <span class="brand-name">xtys</span>
          <span class="brand-ver">MC VAULT</span>
        </div>
      </div>
      <div class="nav-right">
        <button id="soundToggleBtn" class="mc-square-btn" onclick="toggleSound()" title="Звук">
          <!-- Пиксельный динамик -->
          <svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor"><path d="M7 2H9V14H7V12H5V10H2V6H5V4H7V2ZM11 5H13V11H11V5ZM14 3H16V13H14V3Z"/></svg>
        </button>
        <div id="userPill" class="player-tag-pill">Steve</div>
        <button class="mc-square-btn" onclick="SoundFX.playTap(); openDrawerModal()" title="Инвентарь / Меню">
          <svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor"><path d="M2 3H14V5H2V3ZM2 7H14V9H2V7ZM2 11H14V13H2V11Z"/></svg>
        </button>
      </div>
    </div>

    <!-- Minecraft Hero-панель -->
    <div id="heroPanel3D" class="mc-hero-panel">
      <div class="hero-top-row">
        <h1 class="hero-title">xtys · Craft Hub</h1>
        <div class="xp-level-badge">LVL 99</div>
      </div>
      <p class="hero-sub">
        Конфиги, ресурспаки и моды для <b>Bedrock (телефон)</b> и <b>Java (компьютер)</b> — мгновенная выдача скриншота и архива в ЛС.
      </p>

      <!-- 3 слота статистики: Изумруды, Сундук, Голова Стива -->
      <div class="mc-stats-row">
        <div class="mc-stat-slot">
          <div class="stat-num">
            <!-- Пиксельный Изумруд -->
            <svg width="15" height="15" viewBox="0 0 16 16" fill="none">
              <path d="M6 1H10V3H12V5H13V11H12V13H10V15H6V13H4V11H3V5H4V3H6V1Z" fill="#17DD62"/>
              <path d="M6 3H10V5H11V11H10V13H6V11H5V5H6V3Z" fill="#6EFFA3"/>
              <rect x="6" y="5" width="2" height="4" fill="#FFFFFF"/>
            </svg>
            <span id="statDownloads">0</span>
          </div>
          <div class="stat-lbl">Скачиваний<br/>всего</div>
        </div>
        <div class="mc-stat-slot">
          <div class="stat-num">
            <!-- Пиксельный Сундук -->
            <svg width="15" height="15" viewBox="0 0 16 16" fill="none">
              <rect x="2" y="3" width="12" height="10" fill="#B46E2A"/>
              <rect x="2" y="3" width="12" height="4" fill="#D1883C"/>
              <rect x="2" y="7" width="12" height="1" fill="#2B1B0E"/>
              <rect x="7" y="6" width="2" height="3" fill="#E5E7EB"/>
            </svg>
            +<span id="statPacks">0</span>
          </div>
          <div class="stat-lbl">Файлов<br/>в сундуке</div>
        </div>
        <div class="mc-stat-slot">
          <div class="stat-num">
            <!-- Голова Стива -->
            <svg width="15" height="15" viewBox="0 0 16 16" fill="none">
              <rect x="2" y="2" width="12" height="12" fill="#C68E65"/>
              <rect x="2" y="2" width="12" height="3" fill="#4A2E1B"/>
              <rect x="4" y="7" width="2" height="2" fill="#FFFFFF"/>
              <rect x="6" y="7" width="1" height="2" fill="#3B2F7A"/>
              <rect x="10" y="7" width="2" height="2" fill="#FFFFFF"/>
              <rect x="9" y="7" width="1" height="2" fill="#3B2F7A"/>
              <rect x="6" y="10" width="4" height="2" fill="#7C472B"/>
            </svg>
            +<span id="statUsers">0</span>
          </div>
          <div class="stat-lbl">Пользователей<br/>в боте</div>
        </div>
      </div>

      <button id="heroActionBtn" class="mc-emerald-btn" onclick="SoundFX.playTap(); handleHeroButton()">
        <span>Открыть каталог</span>
      </button>

      <div class="recent-header">
        <svg class="mc-px-ico" viewBox="0 0 16 16" fill="none"><rect x="6" y="1" width="4" height="2" fill="#92400E"/><rect x="5" y="3" width="6" height="2" fill="#E0F2FE"/><rect x="4" y="5" width="8" height="8" rx="1" fill="#38BDF8"/><rect x="5" y="7" width="6" height="5" fill="#A3E635"/><rect x="6" y="8" width="2" height="3" fill="#FEF08A"/></svg><span>Последний лут игроков</span>
      </div>
      <div id="recentStrip" class="recent-strip"></div>
    </div>

    <!-- Каталог xtys -->
    <div id="catalogAnchor">
      <div class="section-title">Каталог xtys</div>
      <p class="section-desc">Выбирай категорию, листай конфиги, ресурспаки и моды, и устанавливай их</p>

      <!-- Платформы -->
      <div class="platform-tabs">
        <div id="platAll" class="platform-btn active" onclick="setPlatform('all')">
          <svg class="mc-px-ico" viewBox="0 0 16 16" fill="none"><rect x="2" y="2" width="12" height="12" fill="#855834"/><rect x="2" y="2" width="12" height="4" fill="#17DD62"/><rect x="4" y="6" width="3" height="2" fill="#17DD62"/><rect x="10" y="6" width="2" height="2" fill="#17DD62"/></svg><span>Все</span>
        </div>
        <div id="platMobile" class="platform-btn" onclick="setPlatform('mobile')">
          <svg class="mc-px-ico" viewBox="0 0 16 16" fill="none"><path d="M5 2H11V3H13V5H14V11H13V13H11V14H5V13H3V11H2V5H3V3H5V2Z" fill="#0F766E"/><path d="M5 3H11V5H12V11H11V12H5V11H4V5H5V3Z" fill="#14B8A6"/><rect x="6" y="5" width="4" height="4" fill="#5EEAD4"/><rect x="5" y="4" width="2" height="2" fill="#CCFBF1"/></svg><span>На телефон</span>
        </div>
        <div id="platPc" class="platform-btn" onclick="setPlatform('pc')">
          <svg class="mc-px-ico" viewBox="0 0 16 16" fill="none"><rect x="2" y="2" width="12" height="12" fill="#C27849"/><rect x="3" y="3" width="10" height="10" fill="#D99B66"/><rect x="5" y="5" width="6" height="6" fill="#1E293B"/><rect x="6" y="6" width="2" height="2" fill="#38BDF8"/><rect x="8" y="8" width="2" height="2" fill="#17DD62"/><rect x="8" y="6" width="2" height="2" fill="#EF4444"/></svg><span>Компьютер</span>
        </div>
      </div>

      <!-- Разделы с пиксельными иконками -->
      <div class="cat-pills-bar">
        <div class="cat-pill active" data-cat="all" onclick="setCategory('all')">Все</div>
        <div class="cat-pill" data-cat="cfg" onclick="setCategory('cfg')">
          <!-- Пиксельный редстоун -->
          <svg width="13" height="13" viewBox="0 0 16 16" fill="none"><path d="M6 3H10V5H13V11H10V13H6V11H3V5H6V3Z" fill="#EF4444"/><rect x="6" y="5" width="4" height="4" fill="#FCA5A5"/></svg>
          <span>Конфиги</span>
        </div>
        <div class="cat-pill" data-cat="rp" onclick="setCategory('rp')">
          <!-- Пиксельный блок травы -->
          <svg width="13" height="13" viewBox="0 0 16 16" fill="none"><rect x="2" y="2" width="12" height="12" fill="#855834"/><rect x="2" y="2" width="12" height="4" fill="#17DD62"/><rect x="4" y="6" width="3" height="2" fill="#17DD62"/><rect x="10" y="6" width="2" height="2" fill="#17DD62"/></svg>
          <span>Ресурспаки</span>
        </div>
        <div class="cat-pill" data-cat="mod" onclick="setCategory('mod')">
          <!-- Пиксельный алмазный меч -->
          <svg width="13" height="13" viewBox="0 0 16 16" fill="none"><path d="M11 2H14V5L7 12L4 9L11 2Z" fill="#38BDF8"/><path d="M3 10L6 13L4 15L1 12L3 10Z" fill="#92400E"/></svg>
          <span>Моды</span>
        </div>
      </div>

      <div class="search-wrap">
        <span class="search-ico">
          <svg width="15" height="15" viewBox="0 0 16 16" fill="currentColor"><path d="M6 2H10V3H11V4H12V8H11V9H10V10H11V11H12V12H13V13H14V14H12V13H11V12H10V11H9V10H6V9H5V8H4V4H5V3H6V2ZM6 4V8H10V4H6Z"/></svg>
        </span>
        <input id="searchInput" class="search-input" type="text" placeholder="Поиск по конфигам, РП и модам..." oninput="onSearchChange()" />
      </div>

      <div class="filter-sort-row">
        <button class="mc-control-btn" onclick="SoundFX.playTap(); openFiltersModal()">
          <span>☰ Фильтры</span> <span id="filterDot" class="filter-active-dot"></span>
        </button>
        <button class="mc-control-btn" onclick="cycleSortMode()">
          <span id="sortLabel">⌄ Сначала новые</span>
        </button>
      </div>

      <!-- Сетка 3D Minecraft карточек -->
      <div id="cardsGrid" class="cards-grid"></div>

      <!-- Пагинация -->
      <div id="paginationBar" class="pagination-bar"></div>

      <!-- Нижний блок поддержки (Книга и перо) -->
      <div class="support-footer-card">
        <div style="margin-bottom:8px;">
          <!-- Пиксельная Книга с пером -->
          <svg width="28" height="28" viewBox="0 0 16 16" fill="none">
            <rect x="3" y="2" width="9" height="12" rx="1" fill="#991B1B"/>
            <rect x="4" y="3" width="7" height="10" fill="#FEF3C7"/>
            <rect x="11" y="1" width="3" height="3" fill="#FFFFFF"/>
            <rect x="9" y="3" width="3" height="3" fill="#E5E7EB"/>
          </svg>
        </div>
        <div style="font-family:var(--font-pixel); font-weight:700; font-size:13px; margin-bottom:6px; color:#fff;">Нужна помощь с установкой?</div>
        <div style="font-size:12px; color:var(--muted); line-height:1.4; margin-bottom:14px;">
          Напиши в поддержку xtys в Telegram — подскажем, куда закинуть конфиг, ресурспак или мод.
        </div>
        <button class="mc-emerald-btn" style="padding:12px;" onclick="SoundFX.playTap(); openSupportAccount()">
          <svg class="mc-px-ico" viewBox="0 0 16 16" fill="none"><rect x="3" y="2" width="9" height="12" fill="#991B1B"/><rect x="4" y="3" width="7" height="10" fill="#FEF3C7"/><rect x="11" y="1" width="3" height="3" fill="#FFFFFF"/><rect x="9" y="3" width="3" height="3" fill="#E5E7EB"/></svg><span>Написать в поддержку</span>
        </button>
      </div>
    </div>
  </div>

  <!-- Модальное окно: Фильтры -->
  <div id="filtersModal" class="modal-backdrop" onclick="if(event.target===this) closeModal('filtersModal')">
    <div class="modal-sheet">
      <div class="modal-top">
        <div class="modal-heading">Фильтры крафта</div>
        <div style="display:flex; align-items:center; gap:8px;">
          <button class="mc-control-btn" style="padding:6px 10px; font-size:11px;" onclick="SoundFX.playTap(); clearFilterDraft()">Сбросить</button>
          <div class="mc-square-btn" onclick="SoundFX.playTap(); closeModal('filtersModal')">✕</div>
        </div>
      </div>

      <div class="filter-sec-title">Категория</div>
      <div id="filterCatsList"></div>

      <div class="filter-sec-title">Рейтинг</div>
      <div id="filterRating4Row" class="toggle-list-row" onclick="toggleDraftRating(4)">
        <div style="display:flex; align-items:center; gap:10px;">
          <span class="rating-stars-icons">★★★★☆</span>
          <span class="toggle-list-label">4+ и выше</span>
        </div>
        <div class="mc-switch"></div>
      </div>
      <div id="filterRating5Row" class="toggle-list-row" onclick="toggleDraftRating(5)">
        <div style="display:flex; align-items:center; gap:10px;">
          <span class="rating-stars-icons">★★★★★</span>
          <span class="toggle-list-label">5 звезд</span>
        </div>
        <div class="mc-switch"></div>
      </div>

      <div class="filter-sec-title">Автор</div>
      <div class="search-wrap" style="margin-bottom:16px;">
        <span class="search-ico"><svg class="mc-px-ico" viewBox="0 0 16 16" fill="none"><rect x="10" y="2" width="4" height="4" fill="#38BDF8"/><rect x="9" y="3" width="4" height="4" fill="#FBBF24"/><rect x="6" y="6" width="4" height="4" fill="#92400E"/><rect x="3" y="9" width="4" height="4" fill="#78350F"/><rect x="2" y="12" width="2" height="2" fill="#FBBF24"/></svg></span>
        <input id="authorSearchInput" class="search-input" type="text" placeholder="Поиск автора..." />
      </div>

      <button class="mc-emerald-btn" onclick="SoundFX.playTap(); applyFiltersModal()">
        Применить
      </button>
    </div>
  </div>

  <!-- Модальное окно: Обязательная подписка -->
  <div id="subModal" class="modal-backdrop" onclick="if(event.target===this) closeModal('subModal')">
    <div class="modal-sheet">
      <div class="modal-top">
        <div class="modal-heading">Доступ к сундуку</div>
        <div class="mc-square-btn" onclick="SoundFX.playTap(); closeModal('subModal')">✕</div>
      </div>
      <p style="font-size:13px; color:var(--muted); margin-top:0; line-height:1.45;">
        Чтобы забрать этот файл в ЛС, подпишись на каналы ниже и нажми проверку:
      </p>
      <div id="missingChannelsList"></div>
      <button class="mc-emerald-btn" style="margin-top:12px;" onclick="SoundFX.playTap(); recheckSubAndDownload()">
        Проверить подписку
      </button>
    </div>
  </div>

  <!-- Модальное окно: Подробно + Оценка 1–5 звёзд -->
  <div id="infoModal" class="modal-backdrop" onclick="if(event.target===this) closeModal('infoModal')">
    <div class="modal-sheet">
      <div class="modal-top">
        <div id="infoModalTitle" class="modal-heading">Предмет</div>
        <div class="mc-square-btn" onclick="SoundFX.playTap(); closeModal('infoModal')">✕</div>
      </div>
      <img id="infoModalImg" style="width:100%; border-radius:14px; border:2px solid #040507; max-height:230px; object-fit:cover; margin-bottom:12px;" src="" />
      <div id="infoModalMeta" style="font-size:12.5px; color:var(--muted); margin-bottom:10px; line-height:1.55;"></div>
      <div id="infoModalDesc" style="font-size:13.5px; line-height:1.45; margin-bottom:14px; color:rgba(255,255,255,0.92);"></div>

      <div class="star-rating-box">
        <div style="font-family:var(--font-pixel); font-weight:700; font-size:11.5px; color:var(--gold);">Оцени от 1 до 5 звёзд</div>
        <div id="starsPickerRow" class="stars-picker-row"></div>
        <div id="ratingStatusSub" style="font-size:11.5px; color:var(--muted);">Выбери количество звёзд</div>
      </div>

      <button id="infoModalDlBtn" class="mc-emerald-btn"><svg class="mc-px-ico" viewBox="0 0 16 16" fill="none"><rect x="2" y="3" width="12" height="10" fill="#92400E"/><rect x="2" y="3" width="12" height="4" fill="#D97706"/><rect x="2" y="7" width="12" height="1" fill="#1F1209"/><rect x="7" y="6" width="2" height="3" fill="#FDE047"/></svg><span>Забрать в ЛС</span></button>
    </div>
  </div>

  <!-- Модальное окно: Меню -->
  <div id="drawerModal" class="modal-backdrop" onclick="if(event.target===this) closeModal('drawerModal')">
    <div class="modal-sheet">
      <div class="modal-top">
        <div class="modal-heading">Инвентарь xtys</div>
        <div class="mc-square-btn" onclick="SoundFX.playTap(); closeModal('drawerModal')">✕</div>
      </div>
      <div id="drawerBody"></div>
    </div>
  </div>

  <script>
    const tg = window.Telegram && window.Telegram.WebApp ? window.Telegram.WebApp : null;
    if (tg) {
      tg.ready();
      tg.expand();
      if (tg.setHeaderColor) tg.setHeaderColor('#090b0e');
      if (tg.setBackgroundColor) tg.setBackgroundColor('#090b0e');
    }

    const urlParams = new URLSearchParams(window.location.search);
    const urlUid = parseInt(urlParams.get('uid') || '0', 10) || 0;
    const tgUser = (tg && tg.initDataUnsafe && tg.initDataUnsafe.user) ? tg.initDataUnsafe.user : null;
    const USER_ID = tgUser ? tgUser.id : urlUid;
    const USER_NAME = tgUser ? (tgUser.username ? '@' + tgUser.username : tgUser.first_name) : (USER_ID ? 'Игрок #' + USER_ID : 'Steve');

    if (USER_ID) {
      document.getElementById('userPill').textContent = USER_NAME;
    }

    /* ==========================================
       MINECRAFT ЗВУКИ (КЛИКИ, XP-СФЕРЫ, LEVEL UP)
       ========================================== */
    const SoundFX = {
      ctx: null,
      enabled: true,
      init() {
        if (!this.ctx) {
          const AudioCtx = window.AudioContext || window.webkitAudioContext;
          if (AudioCtx) this.ctx = new AudioCtx();
        }
        if (this.ctx && this.ctx.state === 'suspended') {
          this.ctx.resume().catch(() => {});
        }
      },
      tone(freq, type = 'square', duration = 0.06, gainVal = 0.08, slideTo = null) {
        if (!this.enabled) return;
        try {
          this.init();
          if (!this.ctx) return;
          const now = this.ctx.currentTime;
          const osc = this.ctx.createOscillator();
          const gain = this.ctx.createGain();
          osc.type = type;
          osc.frequency.setValueAtTime(freq, now);
          if (slideTo) {
            osc.frequency.exponentialRampToValueAtTime(slideTo, now + duration);
          }
          gain.gain.setValueAtTime(gainVal, now);
          gain.gain.exponentialRampToValueAtTime(0.001, now + duration);
          osc.connect(gain);
          gain.connect(this.ctx.destination);
          osc.start(now);
          osc.stop(now + duration);
        } catch (e) {}
      },
      playTap() {
        // Звук нажатия каменной кнопки Minecraft
        this.tone(420, 'square', 0.045, 0.07, 290);
      },
      playSwitch() {
        this.tone(520, 'square', 0.05, 0.07, 680);
      },
      playStar(starNum) {
        // Звук подбора сферы опыта (XP Orb pickup)
        const base = 780 + starNum * 110;
        this.tone(base, 'sine', 0.14, 0.14, base * 1.25);
        setTimeout(() => this.tone(base * 1.5, 'sine', 0.18, 0.11), 65);
      },
      playDownload() {
        // Звук повышения уровня опыта (Minecraft Level Up!)
        const notes = [523.25, 659.25, 783.99, 1046.5];
        notes.forEach((n, idx) => {
          setTimeout(() => this.tone(n, 'triangle', 0.18, 0.13), idx * 75);
        });
      },
      playError() {
        // Звук урона / закрытого сундука
        this.tone(180, 'sawtooth', 0.11, 0.09, 110);
      }
    };

    function toggleSound() {
      SoundFX.enabled = !SoundFX.enabled;
      const btn = document.getElementById('soundToggleBtn');
      btn.innerHTML = SoundFX.enabled
        ? '<svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor"><path d="M7 2H9V14H7V12H5V10H2V6H5V4H7V2ZM11 5H13V11H11V5ZM14 3H16V13H14V3Z"/></svg>'
        : '<svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor"><path d="M7 2H9V14H7V12H5V10H2V6H5V4H7V2ZM11 5H13V7H15V9H13V11H11V9H13V7H11V5Z"/></svg>';
      if (SoundFX.enabled) SoundFX.playTap();
    }

    // Вылет квадратных частиц XP при нажатии
    document.addEventListener('pointerdown', (e) => {
      SoundFX.init();
      const target = e.target.closest('button, .platform-btn, .cat-pill, .pack-card, .recent-chip, .brand-left, .toggle-list-row');
      if (!target) return;

      const x = e.clientX;
      const y = e.clientY;
      for (let i = 0; i < 6; i++) {
        const spark = document.createElement('div');
        spark.className = 'xp-spark';
        if (i % 2 === 1) spark.style.background = '#fbbf24';
        const angle = (Math.PI * 2 * i) / 6 + (Math.random() * 0.5);
        const dist = 22 + Math.random() * 24;
        spark.style.left = x + 'px';
        spark.style.top = y + 'px';
        spark.style.setProperty('--dx', Math.cos(angle) * dist + 'px');
        spark.style.setProperty('--dy', Math.sin(angle) * dist + 'px');
        document.body.appendChild(spark);
        setTimeout(() => spark.remove(), 600);
      }
    }, { passive: true });

    function attach3DTilt(el, maxDeg = 6) {
      if (!el) return;
      const updateTilt = (clientX, clientY) => {
        const rect = el.getBoundingClientRect();
        const px = (clientX - rect.left) / rect.width;
        const py = (clientY - rect.top) / rect.height;
        const rotY = (px - 0.5) * (maxDeg * 2);
        const rotX = (0.5 - py) * (maxDeg * 2);
        el.classList.add('tilting');
        el.style.setProperty('--glare-x', `${(px * 100).toFixed(1)}%`);
        el.style.setProperty('--glare-y', `${(py * 100).toFixed(1)}%`);
        el.style.transform = `rotateX(${rotX.toFixed(2)}deg) rotateY(${rotY.toFixed(2)}deg)`;
      };

      const resetTilt = () => {
        el.classList.remove('tilting');
        el.style.transform = 'rotateX(0deg) rotateY(0deg)';
      };

      el.addEventListener('pointermove', (e) => updateTilt(e.clientX, e.clientY), { passive: true });
      el.addEventListener('pointerleave', resetTilt);
      el.addEventListener('pointerup', resetTilt);
    }

    attach3DTilt(document.getElementById('heroPanel3D'), 4);

    /* ==========================================
       СОСТОЯНИЕ КАТАЛОГА И ФИЛЬТРОВ
       ========================================== */
    const ALL_FILTER_CATS = ["FPS Boost", "Anarchy", "Survival", "PvP", "Vanilla+", "Event"];

    let state = {
      isAdmin: false,
      supportUrl: '',
      items: [],
      recent: [],
      stats: { users: 0, packs: 0, downloads: 0 },
      platform: 'all',
      category: 'all',
      selectedTagCats: [],
      minRating: 0,
      authorQuery: '',
      draftTagCats: [],
      draftMinRating: 0,
      sortMode: 'newest',
      page: 1,
      perPage: 6,
      pendingDownloadItemId: null,
      activeInfoItemId: null
    };

    const SORT_MODES = [
      { key: 'newest', label: '⌄ Сначала новые' },
      { key: 'rating', label: '⌄ По рейтингу ★' },
      { key: 'downloads', label: '⌄ По скачиваниям' }
    ];

    function haptic(type = 'light') {
      try {
        if (tg && tg.HapticFeedback) {
          if (type === 'success') tg.HapticFeedback.notificationOccurred('success');
          else tg.HapticFeedback.impactOccurred(type);
        }
      } catch (e) {}
    }

    function showToast(msg, isErr = false) {
      const el = document.getElementById('toast');
      el.textContent = msg;
      el.classList.toggle('err', isErr);
      el.classList.add('show');
      setTimeout(() => el.classList.remove('show'), 2800);
    }

    function escapeHtml(s) {
      return String(s || '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
    }

    function previewUrl(item) {
      if (item.photo_file_id) {
        return `/api/tg_photo/${encodeURIComponent(item.photo_file_id)}`;
      }
      return `/api/placeholder/${item.id}.png?cat=${item.category}`;
    }

    function openSupportAccount() {
      const url = state.supportUrl;
      if (!url) {
        SoundFX.playError();
        showToast('Контакт поддержки скоро появится', true);
        return;
      }
      if (tg && tg.openTelegramLink && url.includes('t.me/')) {
        tg.openTelegramLink(url);
      } else {
        window.open(url, '_blank');
      }
    }

    async function loadBootstrap() {
      try {
        const res = await fetch(`/api/bootstrap?user_id=${USER_ID}`, {
          headers: { 'Bypass-Tunnel-Reminder': '1', 'ngrok-skip-browser-warning': '1' }
        });
        const data = await res.json();
      state.isAdmin = Boolean(data.is_admin);
      state.supportUrl = data.support_url || '';
      state.items = data.items || [];
      state.recent = data.recent || [];
      state.stats = data.stats || state.stats;

      document.getElementById('statDownloads').textContent = state.stats.downloads || 0;
      document.getElementById('statPacks').textContent = state.stats.packs || 0;
      document.getElementById('statUsers').textContent = state.stats.users || 0;

      if (state.isAdmin) {
        document.getElementById('heroActionBtn').innerHTML = '<svg class="mc-px-ico" viewBox="0 0 16 16" fill="none"><path d="M2 4L5 7L8 3L11 7L14 4V12H2V4Z" fill="#FBBF24"/><rect x="2" y="11" width="12" height="2" fill="#D97706"/><rect x="7" y="7" width="2" height="2" fill="#EF4444"/></svg><span>Админ-панель (/admin)</span>';
      }

        renderRecentStrip();
        renderCatalog();
      } catch (err) {
        console.error('Bootstrap error:', err);
        document.getElementById('cardsGrid').innerHTML = `
          <div style="grid-column: 1 / -1; text-align:center; padding:28px 16px; border-radius:16px; background:#13171e; border:2px solid #050608; color:var(--muted);">
            <div style="font-family:var(--font-pixel); font-weight:700; color:#fff; margin-bottom:8px;">Переподключение...</div>
            <button class="mc-emerald-btn" style="max-width:220px; margin:0 auto;" onclick="loadBootstrap()"><svg class="mc-px-ico" viewBox="0 0 16 16" fill="none"><path d="M5 2H11V3H13V5H14V11H13V13H11V14H5V13H3V11H2V5H3V3H5V2Z" fill="#64748B"/><rect x="4" y="4" width="8" height="8" fill="#0F172A"/><rect x="8" y="5" width="2" height="3" fill="#EF4444"/><rect x="6" y="8" width="2" height="3" fill="#E2E8F0"/></svg><span>Обновить каталог</span></button>
          </div>
        `;
      }
    }

    function renderRecentStrip() {
      const strip = document.getElementById('recentStrip');
      if (!state.recent.length) {
        strip.innerHTML = `
          <div class="recent-chip" style="flex:1; justify-content:center; color:var(--muted); font-size:12px;">
            Здесь появится последний скачанный лут
          </div>
        `;
        return;
      }
      strip.innerHTML = state.recent.map(r => `
        <div class="recent-chip" onclick="triggerDownload(${r.item_id})">
          <img class="recent-thumb" src="${r.photo_file_id ? '/api/tg_photo/' + encodeURIComponent(r.photo_file_id) : '/api/placeholder/' + r.item_id + '.png'}" />
          <div style="min-width:0; flex:1;">
            <div style="font-size:12.5px; font-weight:700; color:#fff; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${escapeHtml(r.item_title)}</div>
            <div style="font-size:11px; color:var(--muted); margin-top:2px;">Забрал: ${escapeHtml(r.user_name)}</div>
          </div>
        </div>
      `).join('');
    }

    function getFilteredItems() {
      const q = document.getElementById('searchInput').value.trim().toLowerCase();
      const authorQ = (state.authorQuery || '').trim().toLowerCase();

      let arr = state.items.filter(it => {
        if (state.platform !== 'all' && (it.platform || 'pc') !== state.platform) return false;
        if (state.category !== 'all' && it.category !== state.category) return false;

        if (state.selectedTagCats.length > 0) {
          const itemTagsLower = (it.tags || '').toLowerCase();
          const hasAny = state.selectedTagCats.some(tc => itemTagsLower.includes(tc.toLowerCase()));
          if (!hasAny) return false;
        }

        if (state.minRating === 4) {
          if ((it.rating_avg || 0) < 4.0) return false;
        } else if (state.minRating === 5) {
          if ((it.rating_avg || 0) < 4.95 || (it.rating_count || 0) === 0) return false;
        }

        if (authorQ) {
          const aName = (it.author_name || 'xtys').toLowerCase();
          if (!aName.includes(authorQ)) return false;
        }

        if (q) {
          const hay = `${it.title} ${it.file_name} ${it.description} ${it.tags} ${it.author_name}`.toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });

      if (state.sortMode === 'rating') {
        arr = [...arr].sort((a, b) => (b.rating_avg || 0) - (a.rating_avg || 0) || (b.rating_count || 0) - (a.rating_count || 0));
      } else if (state.sortMode === 'downloads') {
        arr = [...arr].sort((a, b) => (b.downloads || 0) - (a.downloads || 0));
      } else {
        arr = [...arr].sort((a, b) => (b.id || 0) - (a.id || 0));
      }
      return arr;
    }

    function renderCatalog() {
      const grid = document.getElementById('cardsGrid');
      const pagBar = document.getElementById('paginationBar');
      const filtered = getFilteredItems();

      const hasFilters = state.selectedTagCats.length > 0 || state.minRating > 0 || Boolean(state.authorQuery);
      document.getElementById('filterDot').style.display = hasFilters ? 'inline-block' : 'none';

      const totalPages = Math.max(1, Math.ceil(filtered.length / state.perPage));
      if (state.page > totalPages) state.page = totalPages;

      const startIdx = (state.page - 1) * state.perPage;
      const pageItems = filtered.slice(startIdx, startIdx + state.perPage);

      if (!pageItems.length) {
        grid.innerHTML = `
          <div style="grid-column: 1 / -1; text-align:center; padding:36px 16px; border-radius:16px; background:#13171e; border:2px solid #050608; color:var(--muted);">
            <div style="font-family:var(--font-pixel); font-weight:700; color:#fff; margin-bottom:6px;">В сундуке пусто</div>
            <div style="font-size:12.5px;">Попробуй сбросить фильтры или выбрать другой раздел</div>
          </div>
        `;
        pagBar.innerHTML = '';
        return;
      }

      grid.innerHTML = pageItems.map((item, idx) => {
        const platLabel = (item.platform || 'pc') === 'mobile' ? 'BEDROCK' : 'JAVA';
        const catLabel = item.category === 'cfg' ? 'CFG' : (item.category === 'mod' ? 'MOD' : 'RP');
        const rawTags = (item.tags || '').split(',').map(t => t.trim()).filter(Boolean).slice(0, 3);
        const stickersHtml = rawTags.map(t => `<span class="sticker-pill">${escapeHtml(t)}</span>`).join('');
        const ratingText = (item.rating_count || 0) > 0
          ? `<svg class="mc-px-ico" style="width:12px;height:12px;" viewBox="0 0 16 16" fill="none"><path d="M7 1H9V5H11V7H15V9H11V11H9V15H7V11H5V9H1V7H5V5H7V1Z" fill="#FDE047"/><rect x="7" y="7" width="2" height="2" fill="#FFFFFF"/></svg> ${Number(item.rating_avg).toFixed(1)}`
          : `<svg class="mc-px-ico" style="width:12px;height:12px;" viewBox="0 0 16 16" fill="none"><path d="M7 1H9V5H11V7H15V9H11V11H9V15H7V11H5V9H1V7H5V5H7V1Z" fill="#FDE047"/><rect x="7" y="7" width="2" height="2" fill="#FFFFFF"/></svg> 0.0`;

        return `
          <div class="pack-card" style="animation-delay:${idx * 0.04}s">
            <div class="card-thumb-box" onclick="SoundFX.playTap(); openInfoModal(${item.id})">
              <img class="card-thumb-img" src="${previewUrl(item)}" loading="lazy" alt="${escapeHtml(item.title)}" />
              <div class="stickers-overlay">${stickersHtml}</div>
              <div class="platform-corner-badge">${platLabel} · ${catLabel}</div>
            </div>
            <div class="card-name">${escapeHtml(item.title)}</div>
            <div class="card-meta-row">
              <span class="card-size-emerald">${escapeHtml(item.file_size || 'ZIP')}</span>
              <button class="card-rating-btn" onclick="SoundFX.playTap(); openInfoModal(${item.id})">
                ${ratingText}
              </button>
            </div>
            <div class="card-short-desc">${escapeHtml(item.description || item.file_name || '')}</div>
            <div class="card-btn-row">
              <button class="info-sq-btn" onclick="SoundFX.playTap(); openInfoModal(${item.id})" title="Подробнее">
                <svg width="14" height="14" viewBox="0 0 16 16" fill="currentColor"><path d="M7 3H9V5H7V3ZM7 7H9V13H7V7Z"/></svg>
              </button>
              <button id="dl-btn-${item.id}" class="download-mc-btn" onclick="triggerDownload(${item.id})">
                <svg class="mc-px-ico" viewBox="0 0 16 16" fill="none"><rect x="2" y="3" width="12" height="10" fill="#92400E"/><rect x="2" y="3" width="12" height="4" fill="#D97706"/><rect x="2" y="7" width="12" height="1" fill="#1F1209"/><rect x="7" y="6" width="2" height="3" fill="#FDE047"/></svg><span>Скачать</span>
              </button>
            </div>
          </div>
        `;
      }).join('');

      grid.querySelectorAll('.pack-card').forEach(card => attach3DTilt(card, 6));
      renderPagination(totalPages);
    }

    function renderPagination(totalPages) {
      const bar = document.getElementById('paginationBar');
      if (totalPages <= 1) {
        bar.innerHTML = '';
        return;
      }

      let html = `<button class="page-btn" onclick="goPage(${Math.max(1, state.page - 1)})">&lt;</button>`;
      for (let p = 1; p <= totalPages; p++) {
        if (p === 1 || p === totalPages || Math.abs(p - state.page) <= 1) {
          html += `<button class="page-btn ${p === state.page ? 'active' : ''}" onclick="goPage(${p})">${p}</button>`;
        } else if (Math.abs(p - state.page) === 2) {
          html += `<span class="page-btn" style="cursor:default;">..</span>`;
        }
      }
      html += `<button class="page-btn" onclick="goPage(${Math.min(totalPages, state.page + 1)})">&gt;</button>`;
      bar.innerHTML = html;
    }

    function goPage(p) {
      SoundFX.playSwitch();
      haptic('light');
      state.page = p;
      renderCatalog();
      document.getElementById('catalogAnchor').scrollIntoView({ behavior: 'smooth' });
    }

    function setPlatform(plat) {
      SoundFX.playSwitch();
      haptic('light');
      state.platform = plat;
      state.page = 1;
      document.getElementById('platAll').classList.toggle('active', plat === 'all');
      document.getElementById('platMobile').classList.toggle('active', plat === 'mobile');
      document.getElementById('platPc').classList.toggle('active', plat === 'pc');
      renderCatalog();
    }

    function setCategory(cat) {
      SoundFX.playSwitch();
      haptic('light');
      state.category = cat;
      state.page = 1;
      document.querySelectorAll('.cat-pill').forEach(el => el.classList.toggle('active', el.dataset.cat === cat));
      renderCatalog();
    }

    function onSearchChange() {
      state.page = 1;
      renderCatalog();
    }

    function cycleSortMode() {
      SoundFX.playTap();
      haptic('light');
      const curIdx = SORT_MODES.findIndex(m => m.key === state.sortMode);
      const next = SORT_MODES[(curIdx + 1) % SORT_MODES.length];
      state.sortMode = next.key;
      state.page = 1;
      document.getElementById('sortLabel').textContent = next.label;
      renderCatalog();
    }

    function openFiltersModal() {
      state.draftTagCats = [...state.selectedTagCats];
      state.draftMinRating = state.minRating;
      document.getElementById('authorSearchInput').value = state.authorQuery || '';
      renderFiltersModalUI();
      document.getElementById('filtersModal').classList.add('open');
    }

    function renderFiltersModalUI() {
      const box = document.getElementById('filterCatsList');
      box.innerHTML = ALL_FILTER_CATS.map(cat => {
        const checked = state.draftTagCats.includes(cat) ? 'checked' : '';
        return `
          <div class="toggle-list-row ${checked}" onclick="toggleDraftCat('${cat}')">
            <span class="toggle-list-label">${escapeHtml(cat)}</span>
            <div class="mc-switch"></div>
          </div>
        `;
      }).join('');

      document.getElementById('filterRating4Row').classList.toggle('checked', state.draftMinRating === 4);
      document.getElementById('filterRating5Row').classList.toggle('checked', state.draftMinRating === 5);
    }

    function toggleDraftCat(cat) {
      SoundFX.playTap();
      haptic('light');
      const idx = state.draftTagCats.indexOf(cat);
      if (idx >= 0) state.draftTagCats.splice(idx, 1);
      else state.draftTagCats.push(cat);
      renderFiltersModalUI();
    }

    function toggleDraftRating(val) {
      SoundFX.playTap();
      haptic('light');
      state.draftMinRating = (state.draftMinRating === val) ? 0 : val;
      renderFiltersModalUI();
    }

    function clearFilterDraft() {
      state.draftTagCats = [];
      state.draftMinRating = 0;
      document.getElementById('authorSearchInput').value = '';
      renderFiltersModalUI();
    }

    function applyFiltersModal() {
      state.selectedTagCats = [...state.draftTagCats];
      state.minRating = state.draftMinRating;
      state.authorQuery = document.getElementById('authorSearchInput').value.trim();
      state.page = 1;
      closeModal('filtersModal');
      renderCatalog();
    }

    function resetAllFilters() {
      state.platform = 'all';
      state.category = 'all';
      state.selectedTagCats = [];
      state.minRating = 0;
      state.authorQuery = '';
      state.sortMode = 'newest';
      state.page = 1;
      document.getElementById('searchInput').value = '';
      setPlatform('all');
      setCategory('all');
      document.getElementById('sortLabel').textContent = '⌄ Сначала новые';
    }

    async function triggerDownload(itemId) {
      if (!USER_ID) {
        SoundFX.playError();
        showToast('Открой мини-приложение в Telegram', true);
        return;
      }
      state.pendingDownloadItemId = itemId;
      const btn = document.getElementById(`dl-btn-${itemId}`);
      if (btn) {
        btn.disabled = true;
        btn.textContent = '...';
      }

      try {
        const res = await fetch('/api/download', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ user_id: USER_ID, item_id: itemId })
        });
        const data = await res.json();

        if (data.ok) {
          SoundFX.playDownload();
          haptic('success');
          showToast('+XP Фото и файл выданы в ЛС!');
          await loadBootstrap();
        } else if (data.code === 'SUB_REQUIRED') {
          SoundFX.playError();
          haptic('medium');
          openSubModal(data.missing_channels || []);
        } else {
          SoundFX.playError();
          showToast(data.message || 'Ошибка', true);
        }
      } catch (e) {
        SoundFX.playError();
        showToast('Ошибка сети', true);
      } finally {
        if (btn) {
          btn.disabled = false;
          btn.innerHTML = '<svg class="mc-px-ico" viewBox="0 0 16 16" fill="none"><rect x="2" y="3" width="12" height="10" fill="#92400E"/><rect x="2" y="3" width="12" height="4" fill="#D97706"/><rect x="2" y="7" width="12" height="1" fill="#1F1209"/><rect x="7" y="6" width="2" height="3" fill="#FDE047"/></svg><span>Скачать</span>';
        }
      }
    }

    function openSubModal(channels) {
      const box = document.getElementById('missingChannelsList');
      box.innerHTML = channels.map(ch => `
        <div class="channel-sub-row">
          <div>
            <div style="font-weight:700; font-size:14px;">${escapeHtml(ch.title)}</div>
            <div style="font-size:11.5px; color:var(--muted);">Канал</div>
          </div>
          <a class="sub-link-btn" href="${escapeHtml(ch.invite_url)}" target="_blank" onclick="SoundFX.playTap(); openTgLink(event, '${escapeHtml(ch.invite_url)}')">
            Подписаться
          </a>
        </div>
      `).join('');
      document.getElementById('subModal').classList.add('open');
    }

    function openTgLink(e, url) {
      if (tg && tg.openTelegramLink && url.includes('t.me/')) {
        e.preventDefault();
        tg.openTelegramLink(url);
      }
    }

    async function recheckSubAndDownload() {
      closeModal('subModal');
      if (state.pendingDownloadItemId) {
        await triggerDownload(state.pendingDownloadItemId);
      }
    }

    function openInfoModal(itemId) {
      const item = state.items.find(x => x.id === itemId);
      if (!item) return;
      state.activeInfoItemId = itemId;

      const platTxt = (item.platform || 'pc') === 'mobile' ? 'Bedrock (На телефон)' : 'Java (Компьютер)';
      const catTxt = item.category === 'cfg' ? 'Конфиг' : (item.category === 'mod' ? 'Мод' : 'Ресурспак');
      const ratingTxt = (item.rating_count || 0) > 0
        ? `${Number(item.rating_avg).toFixed(1)} / 5 (${item.rating_count})`
        : 'нет оценок';

      document.getElementById('infoModalTitle').textContent = item.title;
      document.getElementById('infoModalImg').src = previewUrl(item);
      document.getElementById('infoModalMeta').innerHTML =
        `${platTxt} · ${catTxt} · Автор: <b>${escapeHtml(item.author_name || 'xtys')}</b><br/>` +
        `Память: <b style="color:var(--emerald);">${escapeHtml(item.file_size)}</b> · Рейтинг: <b style="color:var(--gold);">${ratingTxt}</b> · Скачиваний: <b>${item.downloads}</b>`;
      document.getElementById('infoModalDesc').textContent = item.description || item.file_name;

      renderStarPicker(item.user_rating || 0, item.rating_avg || 0, item.rating_count || 0);

      document.getElementById('infoModalDlBtn').onclick = () => {
        closeModal('infoModal');
        triggerDownload(item.id);
      };
      document.getElementById('infoModal').classList.add('open');
    }

    function renderStarPicker(userStars, avgStars, countStars) {
      const row = document.getElementById('starsPickerRow');
      const sub = document.getElementById('ratingStatusSub');
      let html = '';
      for (let s = 1; s <= 5; s++) {
        const lit = s <= userStars ? 'lit' : '';
        html += `<button class="star-pick-btn ${lit}" onclick="submitRating(${s})"><svg class="mc-px-ico" style="width:12px;height:12px;" viewBox="0 0 16 16" fill="none"><path d="M7 1H9V5H11V7H15V9H11V11H9V15H7V11H5V9H1V7H5V5H7V1Z" fill="#FDE047"/><rect x="7" y="7" width="2" height="2" fill="#FFFFFF"/></svg></button>`;
      }
      row.innerHTML = html;

      if (userStars > 0) {
        sub.textContent = `Твоя оценка: ${userStars} ★ · Общий рейтинг: ${Number(avgStars).toFixed(1)} (${countStars})`;
      } else {
        sub.textContent = countStars > 0
          ? `Общий рейтинг: ${Number(avgStars).toFixed(1)} (${countStars}) — нажми на звезду`
          : 'Оцени первым от 1 до 5 звёзд';
      }
    }

    async function submitRating(stars) {
      if (!USER_ID) {
        SoundFX.playError();
        showToast('Открой мини-приложение в Telegram', true);
        return;
      }
      const itemId = state.activeInfoItemId;
      if (!itemId) return;

      SoundFX.playStar(stars);
      haptic('medium');
      try {
        const res = await fetch('/api/rate', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ user_id: USER_ID, item_id: itemId, stars })
        });
        const data = await res.json();
        if (data.ok) {
          haptic('success');
          showToast(`+XP Оценка ${stars} ★ принята!`);
          const item = state.items.find(x => x.id === itemId);
          if (item) {
            item.user_rating = stars;
            item.rating_avg = data.rating_avg;
            item.rating_count = data.rating_count;
          }
          renderStarPicker(stars, data.rating_avg, data.rating_count);
          renderCatalog();
        }
      } catch (e) {
        showToast('Ошибка оценки', true);
      }
    }

    function handleHeroButton() {
      if (state.isAdmin) {
        if (tg) tg.close();
        else showToast('Открой чат с ботом и нажми /admin');
      } else {
        document.getElementById('catalogAnchor').scrollIntoView({ behavior: 'smooth' });
      }
    }

    function openDrawerModal() {
      const body = document.getElementById('drawerBody');
      if (state.isAdmin) {
        body.innerHTML = `
          <div style="padding:14px; border-radius:14px; background:#181c26; border:2px solid #040507; margin-bottom:12px;">
            <div style="font-family:var(--font-pixel); font-weight:700; font-size:12.5px; color:var(--emerald); margin-bottom:6px;">Командный блок</div>
            <div style="font-size:12.5px; color:var(--muted); line-height:1.45;">
              Загрузка модов, ресурспаков и конфигов, настройка обязательных подписок и аккаунта поддержки находятся в чате по команде <code>/admin</code>.
            </div>
          </div>
          <button class="mc-emerald-btn" style="margin-bottom:12px;" onclick="SoundFX.playTap(); if(tg) tg.close();">
            Перейти в /admin
          </button>
          <button class="mc-control-btn" style="width:100%; margin-bottom:14px; padding:12px;" onclick="SoundFX.playTap(); openSupportAccount()">
            <svg class="mc-px-ico" viewBox="0 0 16 16" fill="none"><rect x="3" y="2" width="9" height="12" fill="#991B1B"/><rect x="4" y="3" width="7" height="10" fill="#FEF3C7"/><rect x="11" y="1" width="3" height="3" fill="#FFFFFF"/><rect x="9" y="3" width="3" height="3" fill="#E5E7EB"/></svg><span>Написать в поддержку</span>
          </button>
          <div style="font-family:var(--font-pixel); font-weight:700; font-size:11.5px; margin-bottom:8px;">Предметы в сундуке:</div>
          ${state.items.slice(0, 14).map(it => `
            <div class="channel-sub-row">
              <div style="min-width:0; flex:1;">
                <div style="font-weight:700; font-size:13px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">
                  ${escapeHtml(it.title)}
                </div>
                <div style="font-size:11px; color:var(--muted);">${(it.platform || 'pc') === 'mobile' ? 'Телефон' : 'ПК'} · ${escapeHtml(it.file_size)} · ★ ${it.rating_avg || 0}</div>
              </div>
              <button class="info-sq-btn" onclick="SoundFX.playTap(); adminDelete(${it.id})">✕</button>
            </div>
          `).join('')}
        `;
      } else {
        body.innerHTML = `
          <div style="padding:14px; border-radius:14px; background:#181c26; border:2px solid #040507; margin-bottom:12px;">
            <div style="font-family:var(--font-pixel); font-size:13px; margin-bottom:6px;">${escapeHtml(USER_NAME)}</div>
            <div style="font-size:12.5px; color:var(--muted); line-height:1.4;">Выбирай конфиги, ресурспаки и моды на телефон или компьютер, оценивай их от 1 до 5 звёзд и забирай в ЛС.</div>
          </div>
          <button class="mc-emerald-btn" style="margin-bottom:10px;" onclick="SoundFX.playTap(); openSupportAccount()">
            <svg class="mc-px-ico" viewBox="0 0 16 16" fill="none"><rect x="3" y="2" width="9" height="12" fill="#991B1B"/><rect x="4" y="3" width="7" height="10" fill="#FEF3C7"/><rect x="11" y="1" width="3" height="3" fill="#FFFFFF"/><rect x="9" y="3" width="3" height="3" fill="#E5E7EB"/></svg><span>Написать в поддержку</span>
          </button>
          <button class="mc-control-btn" style="width:100%; padding:12px;" onclick="SoundFX.playTap(); closeModal('drawerModal')">
            Закрыть инвентарь
          </button>
        `;
      }
      document.getElementById('drawerModal').classList.add('open');
    }

    async function adminDelete(itemId) {
      if (!confirm('Удалить этот файл?')) return;
      await fetch('/api/delete_item', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: USER_ID, item_id: itemId })
      });
      showToast('Удалено');
      closeModal('drawerModal');
      await loadBootstrap();
    }

    function closeModal(id) {
      document.getElementById(id).classList.remove('open');
    }

    /* ==========================================
       3D MINECRAFT ФОН: ЛЕТАЮЩИЕ БЛОКИ И XP-ОРБЫ
       ========================================== */
    (function initMinecraftWorldBg() {
      const canvas = document.getElementById('mcCanvas');
      const ctx = canvas.getContext('2d');
      let w, h;
      const blocks = [];
      const xpOrbs = [];

      function resize() {
        w = canvas.width = window.innerWidth;
        h = canvas.height = window.innerHeight;
      }
      window.addEventListener('resize', resize);
      resize();

      const blockTypes = [
        { top: '#22e56b', left: '#784e2d', right: '#5c3a21' }, // Grass block
        { top: '#38bdf8', left: '#1e293b', right: '#0f172a' }, // Diamond ore
        { top: '#34d399', left: '#065f46', right: '#064e3b' }, // Emerald block
        { top: '#c084fc', left: '#3b0764', right: '#2e1065' }  // Enchanted obsidian
      ];

      for (let i = 0; i < 11; i++) {
        blocks.push({
          x: Math.random() * w,
          y: Math.random() * h,
          size: Math.random() * 14 + 12,
          vy: -(Math.random() * 0.25 + 0.1),
          vx: (Math.random() - 0.5) * 0.12,
          bob: Math.random() * Math.PI * 2,
          type: blockTypes[i % blockTypes.length]
        });
      }

      for (let i = 0; i < 36; i++) {
        xpOrbs.push({
          x: Math.random() * w,
          y: Math.random() * h,
          r: Math.random() * 2.4 + 1.4,
          vy: -(Math.random() * 0.45 + 0.15),
          phase: Math.random() * Math.PI * 2
        });
      }

      function drawIsoCube(b) {
        const s = b.size;
        const dx = s * 0.86;
        const dy = s * 0.5;
        const swayX = Math.sin(b.bob) * 6;

        ctx.save();
        ctx.translate(b.x + swayX, b.y);
        ctx.globalAlpha = 0.28;

        // Верхняя грань
        ctx.beginPath();
        ctx.moveTo(0, -s);
        ctx.lineTo(dx, -dy);
        ctx.lineTo(0, 0);
        ctx.lineTo(-dx, -dy);
        ctx.closePath();
        ctx.fillStyle = b.type.top;
        ctx.fill();

        // Левая грань
        ctx.beginPath();
        ctx.moveTo(-dx, -dy);
        ctx.lineTo(0, 0);
        ctx.lineTo(0, s);
        ctx.lineTo(-dx, dy);
        ctx.closePath();
        ctx.fillStyle = b.type.left;
        ctx.fill();

        // Правая грань
        ctx.beginPath();
        ctx.moveTo(0, 0);
        ctx.lineTo(dx, -dy);
        ctx.lineTo(dx, dy);
        ctx.lineTo(0, s);
        ctx.closePath();
        ctx.fillStyle = b.type.right;
        ctx.fill();

        ctx.restore();
      }

      function loop() {
        ctx.clearRect(0, 0, w, h);

        for (const b of blocks) {
          b.bob += 0.018;
          b.y += b.vy;
          b.x += b.vx;
          if (b.y < -40) { b.y = h + 40; b.x = Math.random() * w; }
          if (b.x < -40) b.x = w + 40;
          if (b.x > w + 40) b.x = -40;
          drawIsoCube(b);
        }

        for (const orb of xpOrbs) {
          orb.phase += 0.05;
          orb.y += orb.vy;
          if (orb.y < -15) { orb.y = h + 15; orb.x = Math.random() * w; }
          const glow = 0.4 + 0.4 * Math.sin(orb.phase);
          ctx.fillStyle = `rgba(163, 230, 53, ${glow})`;
          ctx.fillRect(orb.x - orb.r, orb.y - orb.r, orb.r * 2, orb.r * 2);
        }

        requestAnimationFrame(loop);
      }
      loop();
    })();

    loadBootstrap();
  </script>
</body>
</html>
"""


# ==========================================
#   HTTP-СЕРВЕР MINI APP
# ==========================================
class XtysWebHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def send_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if path in ("/", "/index.html"):
            html = MINI_APP_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return

        if path == "/api/logo.png":
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Cache-Control", "public, max-age=86400")
            self.send_header("Content-Length", str(len(XTYS_LOGO_BYTES)))
            self.end_headers()
            self.wfile.write(XTYS_LOGO_BYTES)
            return

        if path.startswith("/api/placeholder/"):
            seed = path.split("/api/placeholder/")[-1].replace(".png", "")
            cat = (qs.get("cat") or ["rp"])[0]
            png = make_placeholder_png(seed, category=cat)
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Cache-Control", "public, max-age=86400")
            self.send_header("Content-Length", str(len(png)))
            self.end_headers()
            self.wfile.write(png)
            return

        if path.startswith("/api/tg_photo/"):
            file_id = urllib.parse.unquote(path.split("/api/tg_photo/")[-1])
            try:
                f_info = bot.get_file(file_id)
                img_bytes = bot.download_file(f_info.file_path)
                self.send_response(200)
                self.send_header("Content-Type", "image/jpeg")
                self.send_header("Cache-Control", "public, max-age=3600")
                self.send_header("Content-Length", str(len(img_bytes)))
                self.end_headers()
                self.wfile.write(img_bytes)
            except Exception:
                png = make_placeholder_png(file_id, category="rp")
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(png)))
                self.end_headers()
                self.wfile.write(png)
            return

        if path == "/api/bootstrap":
            user_id = int((qs.get("user_id") or [0])[0])
            items = get_items_filtered(None, None, viewer_user_id=user_id)

            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) AS cnt FROM users")
            users_cnt = cur.fetchone()["cnt"]

            cur.execute("""
                SELECT d.item_id, d.item_title, d.user_name, i.photo_file_id
                FROM download_logs d
                LEFT JOIN items i ON i.id = d.item_id
                ORDER BY d.id DESC
                LIMIT 10
            """)
            recent = [dict(r) for r in cur.fetchall()]
            conn.close()

            dl_cnt = sum(int(x.get("downloads") or 0) for x in items)

            self.send_json({
                "is_admin": is_admin(user_id) if user_id else False,
                "support_url": get_support_url(),
                "items": items,
                "recent": recent,
                "stats": {
                    "users": users_cnt,
                    "packs": len(items),
                    "downloads": dl_cnt,
                },
            })
            return

        self.send_json({"error": "Not found"}, status=404)

    def do_POST(self):
        clen = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(clen) if clen > 0 else b"{}"
        try:
            data = json.loads(raw.decode("utf-8"))
        except Exception:
            data = {}

        if self.path == "/api/download":
            user_id = int(data.get("user_id") or 0)
            item_id = int(data.get("item_id") or 0)
            if not user_id or not item_id:
                self.send_json({"ok": False, "message": "Некорректные данные"})
                return

            ok, msg, missing = deliver_item_to_user_dm(user_id, item_id)
            if ok:
                self.send_json({"ok": True, "message": msg})
            elif msg == "SUB_REQUIRED":
                self.send_json({"ok": False, "code": "SUB_REQUIRED", "missing_channels": missing})
            else:
                self.send_json({"ok": False, "message": msg})
            return

        if self.path == "/api/rate":
            user_id = int(data.get("user_id") or 0)
            item_id = int(data.get("item_id") or 0)
            stars = int(data.get("stars") or 5)
            if not user_id or not item_id:
                self.send_json({"ok": False, "message": "Некорректные данные"})
                return
            avg_s, cnt = rate_item(user_id, item_id, stars)
            self.send_json({"ok": True, "rating_avg": avg_s, "rating_count": cnt})
            return

        if self.path == "/api/delete_item":
            user_id = int(data.get("user_id") or 0)
            item_id = int(data.get("item_id") or 0)
            if not is_admin(user_id):
                self.send_json({"ok": False, "message": "Нет прав"}, status=403)
                return
            delete_item_by_id(item_id)
            self.send_json({"ok": True})
            return

        self.send_json({"error": "Not found"}, status=404)


# ==========================================
#   НАДЁЖНЫЙ ЗАПУСК СЕРВЕРА И HTTPS-ТУННЕЛЯ
# ==========================================
ANSI_ESCAPE_RE = re.compile(r"\x1b\[[0-9;]*[a-zA-Z]")
pending_webapp_chats = set()
tunnel_ready_event = threading.Event()
ACTIVE_TUNNEL_SOURCE = ""
tunnel_lock = threading.Lock()


def strip_ansi(text):
    return ANSI_ESCAPE_RE.sub("", text or "")


def start_local_webserver():
    global LOCAL_PORT
    for candidate_port in list(range(LOCAL_PORT, LOCAL_PORT + 30)) + [0]:
        try:
            server = ThreadingHTTPServer(("0.0.0.0", candidate_port), XtysWebHandler)
            LOCAL_PORT = server.server_address[1]
            threading.Thread(target=server.serve_forever, daemon=True).start()
            print(f"[OK] Локальный сервер xtys запущен на порту {LOCAL_PORT}")
            return server
        except OSError:
            continue
    raise RuntimeError("Не удалось открыть локальный порт для веб-сервера.")


def is_tunnel_alive(url, retries=3):
    """Проверяет, что туннель реально отдаёт HTML панели, а не 'no tunnel' или 1033."""
    if not url:
        return False
    for _ in range(retries):
        try:
            req = urllib.request.Request(
                f"{url.rstrip('/')}/",
                headers={
                    "User-Agent": "Mozilla/5.0 XtysHealthCheck/2.0",
                    "Bypass-Tunnel-Reminder": "1",
                    "ngrok-skip-browser-warning": "1",
                },
            )
            with urllib.request.urlopen(req, timeout=6) as resp:
                if resp.status == 200:
                    body = resp.read(2048).decode("utf-8", errors="ignore")
                    if "<!DOCTYPE html>" in body or "xtys" in body:
                        return True
        except Exception:
            pass
        time.sleep(1.2)
    return False


def configure_menu_button(url, chat_id=None):
    if not url:
        return
    target_url = f"{url}?uid={chat_id}" if chat_id else url
    btn = types.MenuButtonWebApp(
        type="web_app",
        text="Открыть панель",
        web_app=types.WebAppInfo(url=target_url),
    )
    try:
        bot.set_chat_menu_button(chat_id=chat_id, menu_button=btn)
        if chat_id is None:
            print("[OK] Кнопка меню «Открыть панель» обновлена в Telegram!")
    except Exception:
        pass


def on_tunnel_url_ready(url, source_name=""):
    global ACTIVE_WEBAPP_URL, ACTIVE_TUNNEL_SOURCE
    if not url:
        return
    with tunnel_lock:
        # Если уже есть живой активный туннель — не перебиваем его
        if ACTIVE_WEBAPP_URL and ACTIVE_WEBAPP_URL != url:
            if is_tunnel_alive(ACTIVE_WEBAPP_URL, retries=1):
                return
        ACTIVE_WEBAPP_URL = url
        ACTIVE_TUNNEL_SOURCE = source_name
        tunnel_ready_event.set()

    print(f"[OK] Виртуальная панель xtys готова ({source_name}): {ACTIVE_WEBAPP_URL}")
    configure_menu_button(ACTIVE_WEBAPP_URL)

    waiting = list(pending_webapp_chats)
    pending_webapp_chats.clear()
    for cid in waiting:
        try:
            send_webapp_button(cid, "🟩 <b>Виртуальная панель xtys готова!</b> Нажми кнопку ниже:")
        except Exception:
            pass


def keep_draining_process_output(proc):
    """Постоянно вычитывает stdout процесса, чтобы буфер не переполнялся и туннель не закрывался."""
    try:
        for _ in proc.stdout:
            pass
    except Exception:
        pass


def run_ssh_tunnel_worker(cmd_args, url_regex, source_name):
    """Запускает SSH-туннель и ДЕРЖИТ процесс живым до его фактического завершения."""
    global ACTIVE_WEBAPP_URL, ACTIVE_TUNNEL_SOURCE
    while True:
        proc = None
        my_url = ""
        try:
            proc = subprocess.Popen(
                cmd_args,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                errors="replace",
                bufsize=1,
            )
            for raw_line in proc.stdout:
                clean_line = strip_ansi(raw_line)
                if not my_url:
                    m = re.search(url_regex, clean_line)
                    if m:
                        candidate = m.group(0).strip().rstrip("/")
                        if is_tunnel_alive(candidate, retries=5):
                            my_url = candidate
                            on_tunnel_url_ready(my_url, source_name)
                            # Продолжаем читать stdout в фоне, НЕ выходя из функции и НЕ убивая proc!
                            keep_draining_process_output(proc)
                            break
            proc.wait()
        except Exception:
            pass
        finally:
            if proc and proc.poll() is None:
                try:
                    proc.terminate()
                except Exception:
                    pass
            if my_url and ACTIVE_WEBAPP_URL == my_url:
                print(f"[!] Туннель {source_name} отключился, переподключаюсь...")
                with tunnel_lock:
                    ACTIVE_WEBAPP_URL = ""
                    ACTIVE_TUNNEL_SOURCE = ""
        time.sleep(3)


def setup_https_tunnel():
    """
    Запускает надёжные HTTPS-туннели (Cloudflare HTTP/2 + Pinggy 443 + localhost.run)
    и следит за их работоспособностью в реальном времени.
    """
    global ACTIVE_WEBAPP_URL, ACTIVE_TUNNEL_SOURCE
    if ACTIVE_WEBAPP_URL:
        configure_menu_button(ACTIVE_WEBAPP_URL)
        tunnel_ready_event.set()
        return

    # 1. Cloudflare Tunnel (HTTP/2)
    def cloudflare_worker():
        global ACTIVE_WEBAPP_URL, ACTIVE_TUNNEL_SOURCE
        cf_exe = os.path.join(SCRIPT_DIR, "cloudflared.exe")
        if not os.path.exists(cf_exe):
            cf_url = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"
            try:
                urllib.request.urlretrieve(cf_url, cf_exe)
            except Exception:
                return

        while True:
            proc = None
            my_url = ""
            try:
                proc = subprocess.Popen(
                    [
                        cf_exe,
                        "tunnel",
                        "--protocol", "http2",
                        "--url", f"http://127.0.0.1:{LOCAL_PORT}",
                        "--no-autoupdate",
                    ],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    errors="replace",
                    bufsize=1,
                )
                candidate_url = ""
                registered = False
                for raw_line in proc.stdout:
                    clean_line = strip_ansi(raw_line)
                    m = re.search(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com", clean_line)
                    if m:
                        candidate_url = m.group(0)
                    if "Registered tunnel connection" in clean_line:
                        registered = True
                    if candidate_url and registered and not my_url:
                        if is_tunnel_alive(candidate_url, retries=6):
                            my_url = candidate_url
                            on_tunnel_url_ready(my_url, "Cloudflare")
                            keep_draining_process_output(proc)
                            break
                proc.wait()
            except Exception:
                pass
            finally:
                if proc and proc.poll() is None:
                    try:
                        proc.terminate()
                    except Exception:
                        pass
                if my_url and ACTIVE_WEBAPP_URL == my_url:
                    print("[!] Cloudflare туннель отключился, переподключаюсь...")
                    with tunnel_lock:
                        ACTIVE_WEBAPP_URL = ""
                        ACTIVE_TUNNEL_SOURCE = ""
            time.sleep(3)

    # 2. Pinggy.io (порт 443, TCP KeepAlive)
    pinggy_cmd = [
        "ssh",
        "-T",
        "-p", "443",
        "-o", "StrictHostKeyChecking=no",
        "-o", "UserKnownHostsFile=/dev/null",
        "-o", "ConnectTimeout=10",
        "-o", "ServerAliveInterval=15",
        "-o", "ServerAliveCountMax=3",
        "-R", f"0:127.0.0.1:{LOCAL_PORT}",
        "a.pinggy.io",
    ]

    # 3. Localhost.run (порт 22, TCP KeepAlive)
    lhr_cmd = [
        "ssh",
        "-T",
        "-o", "StrictHostKeyChecking=no",
        "-o", "UserKnownHostsFile=/dev/null",
        "-o", "ConnectTimeout=10",
        "-o", "ServerAliveInterval=15",
        "-o", "ServerAliveCountMax=3",
        "-R", f"80:127.0.0.1:{LOCAL_PORT}",
        "nokey@localhost.run",
    ]

    # Сторожевой поток (Watchdog): каждые 20 сек проверяет, что активная ссылка отвечает 200 OK
    def health_watchdog():
        global ACTIVE_WEBAPP_URL, ACTIVE_TUNNEL_SOURCE
        while True:
            time.sleep(20)
            cur = ACTIVE_WEBAPP_URL
            if cur and not is_tunnel_alive(cur, retries=2):
                print(f"[!] Текущая ссылка панели перестала отвечать ({cur}), сбрасываю на резерв...")
                with tunnel_lock:
                    if ACTIVE_WEBAPP_URL == cur:
                        ACTIVE_WEBAPP_URL = ""
                        ACTIVE_TUNNEL_SOURCE = ""

    threading.Thread(target=cloudflare_worker, daemon=True).start()
    threading.Thread(
        target=run_ssh_tunnel_worker,
        args=(pinggy_cmd, r"https://[a-zA-Z0-9.-]+\.pinggy\.(link|io|online)", "Pinggy"),
        daemon=True,
    ).start()
    threading.Thread(
        target=run_ssh_tunnel_worker,
        args=(lhr_cmd, r"https://[a-zA-Z0-9.-]+\.lhr\.life", "localhost.run"),
        daemon=True,
    ).start()
    threading.Thread(target=health_watchdog, daemon=True).start()


# ==========================================
#   КЛАВИАТУРЫ И ИНТЕРФЕЙС В БОТЕ (MINECRAFT STYLE)
# ==========================================
def get_user_reply_kb(user_id):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("⚙️ Конфиги", "🎨 Ресурспаки", "⚔️ Моды")
    kb.row("📱 На телефон", "💻 Компьютер")
    if is_admin(user_id):
        kb.row("👑 Админ-панель", "📖 Поддержка")
    else:
        kb.row("📖 Поддержка")
    return kb


def send_webapp_button(chat_id, text="🟩 <b>Выбери нужный раздел в меню или открой лаунчер xtys:</b>"):
    global ACTIVE_WEBAPP_URL
    if ACTIVE_WEBAPP_URL and not is_tunnel_alive(ACTIVE_WEBAPP_URL, retries=1):
        with tunnel_lock:
            ACTIVE_WEBAPP_URL = ""

    if ACTIVE_WEBAPP_URL:
        configure_menu_button(ACTIVE_WEBAPP_URL, chat_id=chat_id)
        personal_url = f"{ACTIVE_WEBAPP_URL}?uid={chat_id}"
        ikb = types.InlineKeyboardMarkup()
        ikb.add(
            types.InlineKeyboardButton(
                text="Открыть панель",
                web_app=types.WebAppInfo(url=personal_url),
            )
        )
        bot.send_message(chat_id, text, reply_markup=ikb)
    else:
        pending_webapp_chats.add(chat_id)
        bot.send_message(
            chat_id,
            "⏳ <b>Запускаю виртуальную панель xtys (5–10 секунд)...</b>\nКак только она подключится, кнопка «Открыть панель» появится здесь автоматически!",
        )


def send_support_message(chat_id):
    sup_url = get_support_url()
    if sup_url:
        ikb = types.InlineKeyboardMarkup()
        ikb.add(types.InlineKeyboardButton(text="📖 Написать в поддержку", url=sup_url))
        bot.send_message(
            chat_id,
            "📖 <b>Поддержка xtys</b>\n\nНажми на кнопку ниже, чтобы написать в личные сообщения поддержки:",
            reply_markup=ikb,
        )
    else:
        bot.send_message(
            chat_id,
            "📖 Аккаунт поддержки пока не задан. Администратор может указать его в /admin → «📖 Поддержка».",
        )


def send_subscription_gate_dm(chat_id, missing_channels, item_id):
    ikb = types.InlineKeyboardMarkup()
    for ch in missing_channels:
        ikb.add(types.InlineKeyboardButton(text=f"📢 Подписаться: {ch['title']}", url=ch["invite_url"]))
    ikb.add(types.InlineKeyboardButton(text="✅ Проверить подписку", callback_data=f"get_item:{item_id}"))

    bot.send_message(
        chat_id,
        "🔒 <b>Сундук закрыт!</b> Подпишись на каналы ниже, чтобы забрать файл в ЛС:",
        reply_markup=ikb,
    )


def get_admin_panel_inline():
    ikb = types.InlineKeyboardMarkup()
    ikb.row(
        types.InlineKeyboardButton("📱 Конфиг (Телефон)", callback_data="adm_add:mobile:cfg"),
        types.InlineKeyboardButton("💻 Конфиг (ПК)", callback_data="adm_add:pc:cfg"),
    )
    ikb.row(
        types.InlineKeyboardButton("📱 РП (Телефон)", callback_data="adm_add:mobile:rp"),
        types.InlineKeyboardButton("💻 РП (ПК)", callback_data="adm_add:pc:rp"),
    )
    ikb.row(
        types.InlineKeyboardButton("📱 Мод (Телефон)", callback_data="adm_add:mobile:mod"),
        types.InlineKeyboardButton("💻 Мод (ПК)", callback_data="adm_add:pc:mod"),
    )
    ikb.row(
        types.InlineKeyboardButton("📢 Обяз. подписка", callback_data="adm_channels"),
        types.InlineKeyboardButton("📦 Сундук файлов", callback_data="adm_list:all"),
    )
    ikb.row(
        types.InlineKeyboardButton("📖 Поддержка", callback_data="adm_support"),
        types.InlineKeyboardButton("👥 Админы", callback_data="adm_admins"),
    )
    ikb.row(
        types.InlineKeyboardButton("📊 Статистика", callback_data="adm_stats"),
        types.InlineKeyboardButton("📨 Рассылка", callback_data="adm_broadcast"),
    )
    return ikb


def show_admin_panel(chat_id, user_id):
    if not is_admin(user_id):
        bot.send_message(chat_id, "⛔ Нет прав доступа.")
        return

    admin_states.pop(user_id, None)
    upload_drafts.pop(user_id, None)
    channel_drafts.pop(user_id, None)
    broadcast_drafts.pop(user_id, None)

    items = get_items_filtered(None, None)
    channels = get_required_channels()
    sup_url = get_support_url() or "не задана"
    cfg_cnt = sum(1 for x in items if x["category"] == "cfg")
    rp_cnt = sum(1 for x in items if x["category"] == "rp")
    mod_cnt = sum(1 for x in items if x["category"] == "mod")

    text = (
        "👑 <b>Командный блок xtys (/admin)</b>\n\n"
        f"• ⚙️ Конфигов: <b>{cfg_cnt}</b>\n"
        f"• 🎨 Ресурспаков: <b>{rp_cnt}</b>\n"
        f"• ⚔️ Модов: <b>{mod_cnt}</b>\n"
        f"• 🔒 Каналов в ОП: <b>{len(channels)}</b>\n"
        f"• 📖 Поддержка: <code>{escape_html(sup_url)}</code>"
    )
    bot.send_message(chat_id, text, reply_markup=get_admin_panel_inline(), disable_web_page_preview=True)


# ==========================================
#   ПОШАГОВАЯ ЗАГРУЗКА: ФОТО+ФАЙЛ -> КАТЕГОРИИ -> ОПИСАНИЕ
# ==========================================
def build_draft_categories_kb(selected_list):
    ikb = types.InlineKeyboardMarkup()
    for i in range(0, len(FILTER_CATEGORIES), 2):
        row_btns = []
        for cat in FILTER_CATEGORIES[i:i + 2]:
            mark = "✅ " if cat in selected_list else "▫️ "
            row_btns.append(types.InlineKeyboardButton(f"{mark}{cat}", callback_data=f"draft_cat:{cat}"))
        ikb.row(*row_btns)
    ikb.row(
        types.InlineKeyboardButton("➡️ Далее", callback_data="draft_cats_done"),
        types.InlineKeyboardButton("❌ Отмена", callback_data="adm_home"),
    )
    return ikb


def prompt_draft_categories(chat_id, user_id, message_id=None):
    draft = upload_drafts.get(user_id)
    if not draft:
        return
    selected = draft.setdefault("selected_cats", ["FPS Boost", "PvP"])
    admin_states[user_id] = "upload_pick_cats"

    text = (
        "🏷 <b>Шаг 2 из 3 — Выбери категории</b>\n"
        f"Выбрано: <b>{escape_html(', '.join(selected) if selected else 'нет')}</b>"
    )
    kb = build_draft_categories_kb(selected)
    if message_id:
        try:
            bot.edit_message_text(text, chat_id=chat_id, message_id=message_id, reply_markup=kb)
            return
        except Exception:
            pass
    bot.send_message(chat_id, text, reply_markup=kb)


def finalize_admin_upload_with_description(chat_id, user_id, description_text=""):
    draft = upload_drafts.pop(user_id, None)
    admin_states.pop(user_id, None)
    if not draft:
        return

    platform = draft.get("platform", "pc")
    category = draft["category"]
    file_name = draft["file_name"]
    file_size = draft["file_size"]
    photo_id = draft["photo_file_id"]
    doc_id = draft["doc_file_id"]
    author_name = draft.get("author_name") or "xtys"
    auto_title = os.path.splitext(file_name)[0] or file_name
    selected_cats = draft.get("selected_cats") or []
    tags_str = ",".join(selected_cats) if selected_cats else "FPS Boost,PvP"

    item_id = create_pack_item(
        platform=platform,
        category=category,
        title=auto_title,
        description=description_text.strip()[:500],
        tags=tags_str,
        author_name=author_name,
        photo_file_id=photo_id,
        doc_file_id=doc_id,
        file_name=file_name,
        file_size=file_size,
        added_by=user_id,
    )

    plat_label = platform_label(platform)
    cat_label = category_label(category)
    ikb = types.InlineKeyboardMarkup()
    ikb.row(
        types.InlineKeyboardButton("✏️ Название", callback_data=f"adm_edit_title:{item_id}"),
        types.InlineKeyboardButton("📝 Описание", callback_data=f"adm_edit_desc:{item_id}"),
        types.InlineKeyboardButton("🏷 Категории", callback_data=f"adm_edit_tags:{item_id}"),
    )
    ikb.row(
        types.InlineKeyboardButton("🗑 Удалить", callback_data=f"adm_del:{item_id}"),
        types.InlineKeyboardButton("👑 В админку", callback_data="adm_home"),
    )

    bot.send_message(
        chat_id,
        f"✅ <b>Предмет добавлен в каталог xtys!</b>\n"
        f"• Издание: <b>{plat_label} → {cat_label}</b>\n"
        f"• Название: <b>{escape_html(auto_title)}</b> · 💎 <b>{file_size}</b>\n"
        f"• Категории: <b>{escape_html(tags_str)}</b>",
    )

    bot.send_photo(chat_id, photo_id)
    bot.send_document(chat_id, doc_id, reply_markup=ikb)


# ==========================================
#   ОБРАБОТЧИКИ КОМАНД
# ==========================================
@bot.message_handler(commands=["start"])
def cmd_start(message):
    became_super = register_user(message.from_user)
    user_id = message.from_user.id

    if ACTIVE_WEBAPP_URL:
        configure_menu_button(ACTIVE_WEBAPP_URL, chat_id=message.chat.id)

    welcome = (
        f"👋 <b>Привет, {escape_html(message.from_user.first_name or 'игрок')}!</b>\n\n"
        "Добро пожаловать в <b>xtys</b>! Здесь ты можешь скачать конфиги, ресурспаки и моды для <b>Minecraft (телефон и ПК)</b> абсолютно бесплатно."
    )
    if became_super:
        welcome += "\n\n👑 <i>Тебе выданы права Главного Администратора (/admin).</i>"

    bot.send_message(message.chat.id, welcome, reply_markup=get_user_reply_kb(user_id))
    send_webapp_button(message.chat.id)


@bot.message_handler(commands=["admin"])
def cmd_admin(message):
    register_user(message.from_user)
    show_admin_panel(message.chat.id, message.from_user.id)


@bot.message_handler(commands=["id"])
def cmd_id(message):
    register_user(message.from_user)
    bot.send_message(message.chat.id, f"ID: <code>{message.from_user.id}</code>")


# ==========================================
#   ОБРАБОТЧИКИ ФОТО И ФАЙЛОВ
# ==========================================
@bot.message_handler(content_types=["photo"])
def on_photo(message):
    user_id = message.from_user.id
    state = admin_states.get(user_id)

    if state == "upload_media" and is_admin(user_id):
        draft = upload_drafts.setdefault(user_id, {})
        draft["photo_file_id"] = message.photo[-1].file_id
        draft["author_name"] = message.from_user.username or message.from_user.first_name or "xtys"

        if draft.get("doc_file_id"):
            prompt_draft_categories(message.chat.id, user_id)
        else:
            def remind_file():
                time.sleep(1.1)
                cur_draft = upload_drafts.get(user_id)
                if cur_draft and cur_draft.get("photo_file_id") and not cur_draft.get("doc_file_id"):
                    bot.send_message(message.chat.id, "📸 Скриншот получен. Теперь отправь сам файл:")

            threading.Thread(target=remind_file, daemon=True).start()
        return

    if state == "broadcast_wait" and is_admin(user_id):
        broadcast_drafts[user_id] = {
            "photo_file_id": message.photo[-1].file_id,
            "text": message.caption or "",
        }
        ikb = types.InlineKeyboardMarkup()
        ikb.row(
            types.InlineKeyboardButton("✅ Отправить", callback_data="adm_bc_send"),
            types.InlineKeyboardButton("❌ Отмена", callback_data="adm_home"),
        )
        bot.send_message(message.chat.id, "Запустить рассылку с этим фото?", reply_markup=ikb)


@bot.message_handler(content_types=["document"])
def on_document(message):
    user_id = message.from_user.id
    state = admin_states.get(user_id)

    if state == "upload_media" and is_admin(user_id):
        doc = message.document
        draft = upload_drafts.setdefault(user_id, {})
        draft["doc_file_id"] = doc.file_id
        draft["file_name"] = doc.file_name or "pack.zip"
        draft["file_size"] = format_file_size(doc.file_size)
        draft["author_name"] = message.from_user.username or message.from_user.first_name or "xtys"

        if draft.get("photo_file_id"):
            prompt_draft_categories(message.chat.id, user_id)
        else:
            def remind_photo():
                time.sleep(1.1)
                cur_draft = upload_drafts.get(user_id)
                if cur_draft and cur_draft.get("doc_file_id") and not cur_draft.get("photo_file_id"):
                    bot.send_message(
                        message.chat.id,
                        f"📦 Архив <code>{escape_html(draft['file_name'])}</code> ({draft['file_size']}) получен. Теперь отправь скриншот (фото):",
                    )

            threading.Thread(target=remind_photo, daemon=True).start()


# ==========================================
#   ОБРАБОТЧИКИ INLINE-КНОПОК
# ==========================================
@bot.callback_query_handler(func=lambda call: True)
def on_callback(call):
    user_id = call.from_user.id
    data = call.data or ""

    if data.startswith("rate:"):
        parts = data.split(":")
        item_id = int(parts[1])
        stars = int(parts[2])
        avg_s, cnt = rate_item(user_id, item_id, stars)
        bot.answer_callback_query(call.id, f"★ Оценка {stars}/5 принята! Рейтинг: {avg_s}")
        return

    if data.startswith("get_item:"):
        item_id = int(data.split(":", 1)[1])
        bot.answer_callback_query(call.id, "Выдаю из сундука...")
        ok, msg, missing = deliver_item_to_user_dm(call.message.chat.id, item_id)
        if not ok:
            if msg == "SUB_REQUIRED":
                send_subscription_gate_dm(call.message.chat.id, missing, item_id)
            else:
                bot.send_message(call.message.chat.id, f"⚠️ {msg}")
        return

    if data.startswith("browse:"):
        _, plat, cat = data.split(":")
        bot.answer_callback_query(call.id)
        p_arg = None if plat == "all" else plat
        c_arg = None if cat == "all" else cat
        items = get_items_filtered(p_arg, c_arg, viewer_user_id=user_id)
        if not items:
            bot.send_message(call.message.chat.id, "В этом разделе пока нет файлов.")
            return
        ikb = types.InlineKeyboardMarkup()
        for it in items[:15]:
            p_tag = "📱" if it.get("platform") == "mobile" else "💻"
            r_str = f"★{it['rating_avg']}" if it["rating_count"] > 0 else "☆0.0"
            ikb.add(
                types.InlineKeyboardButton(
                    f"{p_tag} {it['title']} · {it['file_size']} · {r_str}",
                    callback_data=f"get_item:{it['id']}",
                )
            )
        bot.send_message(call.message.chat.id, "Выбери нужный пак, чтобы получить <b>Фото + Файл</b>:", reply_markup=ikb)
        return

    if not is_admin(user_id):
        bot.answer_callback_query(call.id, "⛔ Нет прав доступа", show_alert=True)
        return

    if data == "adm_home":
        bot.answer_callback_query(call.id)
        show_admin_panel(call.message.chat.id, user_id)
        return

    if data == "adm_support":
        bot.answer_callback_query(call.id)
        admin_states[user_id] = "set_support"
        cur_sup = get_support_url() or "не задана"
        ikb = types.InlineKeyboardMarkup()
        ikb.add(types.InlineKeyboardButton("❌ Отмена", callback_data="adm_home"))
        bot.send_message(
            call.message.chat.id,
            "📖 <b>Настройка аккаунта поддержки</b>\n\n"
            f"Текущая ссылка: <code>{escape_html(cur_sup)}</code>\n\n"
            "Отправь <b>@username</b> или ссылку <code>https://t.me/username</code> аккаунта, на который будет перекидывать кнопка «Поддержка»:",
            reply_markup=ikb,
            disable_web_page_preview=True,
        )
        return

    if data.startswith("adm_add:"):
        parts = data.split(":")
        plat = parts[1]
        cat = parts[2]
        bot.answer_callback_query(call.id)
        admin_states[user_id] = "upload_media"
        upload_drafts[user_id] = {"platform": plat, "category": cat}

        plat_name = platform_label(plat)
        cat_name = category_label(cat)
        ikb = types.InlineKeyboardMarkup()
        ikb.add(types.InlineKeyboardButton("❌ Отмена", callback_data="adm_home"))
        bot.send_message(
            call.message.chat.id,
            f"📤 <b>Шаг 1 из 3 — {plat_name} → {cat_name}</b>\n\n"
            "Отправь <b>Фото (скриншот) + Файл</b>:",
            reply_markup=ikb,
        )
        return

    if data.startswith("draft_cat:"):
        cat_name = data.split(":", 1)[1]
        draft = upload_drafts.get(user_id)
        if not draft:
            bot.answer_callback_query(call.id, "Черновик устарел")
            return
        sel = draft.setdefault("selected_cats", [])
        if cat_name in sel:
            sel.remove(cat_name)
        else:
            sel.append(cat_name)
        bot.answer_callback_query(call.id)
        prompt_draft_categories(call.message.chat.id, user_id, message_id=call.message.message_id)
        return

    if data == "draft_cats_done":
        draft = upload_drafts.get(user_id)
        if not draft:
            bot.answer_callback_query(call.id, "Черновик устарел")
            return
        bot.answer_callback_query(call.id)
        admin_states[user_id] = "upload_enter_desc"
        ikb = types.InlineKeyboardMarkup()
        ikb.row(
            types.InlineKeyboardButton("⏭ Пропустить", callback_data="draft_skip_desc"),
            types.InlineKeyboardButton("❌ Отмена", callback_data="adm_home"),
        )
        bot.send_message(
            call.message.chat.id,
            "📝 <b>Шаг 3 из 3 — Описание файла</b>\n\nНапиши описание (версия игры, особенности) или нажми «Пропустить»:",
            reply_markup=ikb,
        )
        return

    if data == "draft_skip_desc":
        bot.answer_callback_query(call.id)
        finalize_admin_upload_with_description(call.message.chat.id, user_id, "")
        return

    if data == "adm_channels":
        bot.answer_callback_query(call.id)
        channels = get_required_channels()
        ikb = types.InlineKeyboardMarkup()
        lines = ["📢 <b>Обязательная подписка (ОП):</b>\n"]

        if not channels:
            lines.append("<i>Каналы не добавлены.</i>")
        else:
            for ch in channels:
                p_lbl = platform_label(ch.get("platform", "all"))
                lines.append(f"• <b>[{p_lbl}]</b> {escape_html(ch['title'])} (<code>{escape_html(ch['chat_id'])}</code>)")
                ikb.add(
                    types.InlineKeyboardButton(
                        f"❌ Удалить [{p_lbl}]: {ch['title']}",
                        callback_data=f"adm_del_ch:{ch['id']}",
                    )
                )

        ikb.row(
            types.InlineKeyboardButton("📱 + Канал (Телефон)", callback_data="adm_add_ch:mobile"),
            types.InlineKeyboardButton("💻 + Канал (Компьютер)", callback_data="adm_add_ch:pc"),
        )
        ikb.add(types.InlineKeyboardButton("🟩 + Канал (Все версии)", callback_data="adm_add_ch:all"))
        ikb.add(types.InlineKeyboardButton("⬅️ Назад", callback_data="adm_home"))
        bot.send_message(call.message.chat.id, "\n".join(lines), reply_markup=ikb, disable_web_page_preview=True)
        return

    if data.startswith("adm_add_ch:"):
        plat = data.split(":", 1)[1]
        bot.answer_callback_query(call.id)
        admin_states[user_id] = "add_channel"
        channel_drafts[user_id] = {"platform": plat}
        p_lbl = platform_label(plat)
        ikb = types.InlineKeyboardMarkup()
        ikb.add(types.InlineKeyboardButton("❌ Отмена", callback_data="adm_channels"))
        bot.send_message(
            call.message.chat.id,
            f"➕ <b>Канал ОП для раздела: {p_lbl}</b>\n\n"
            "Добавь бота в админы канала и отправь <code>@username</code> канала, "
            "связку <code>-100ID https://t.me/+ссылка</code> или перешли пост из канала:",
            reply_markup=ikb,
        )
        return

    if data.startswith("adm_del_ch:"):
        row_id = int(data.split(":", 1)[1])
        remove_required_channel(row_id)
        bot.answer_callback_query(call.id, "Удалено")
        bot.send_message(call.message.chat.id, "✅ Канал удалён.")
        return

    if data.startswith("adm_edit_title:"):
        item_id = int(data.split(":", 1)[1])
        bot.answer_callback_query(call.id)
        admin_states[user_id] = f"edit_title:{item_id}"
        bot.send_message(call.message.chat.id, "✏️ Введи новое название:")
        return

    if data.startswith("adm_edit_desc:"):
        item_id = int(data.split(":", 1)[1])
        bot.answer_callback_query(call.id)
        admin_states[user_id] = f"edit_desc:{item_id}"
        bot.send_message(call.message.chat.id, "📝 Введи новое описание:")
        return

    if data.startswith("adm_edit_tags:"):
        item_id = int(data.split(":", 1)[1])
        bot.answer_callback_query(call.id)
        admin_states[user_id] = f"edit_tags:{item_id}"
        bot.send_message(call.message.chat.id, "🏷 Введи категории через запятую (<code>FPS Boost, Anarchy, Survival, PvP, Vanilla+, Event</code>):")
        return

    if data.startswith("adm_del:"):
        item_id = int(data.split(":", 1)[1])
        delete_item_by_id(item_id)
        bot.answer_callback_query(call.id, "Удалено")
        bot.send_message(call.message.chat.id, "✅ Файл удалён.")
        return

    if data.startswith("adm_list:"):
        bot.answer_callback_query(call.id)
        items = get_items_filtered(None, None)
        if not items:
            bot.send_message(call.message.chat.id, "Сундук файлов пуст.")
            return

        ikb = types.InlineKeyboardMarkup()
        for it in items[:20]:
            p_ico = "📱" if it.get("platform") == "mobile" else "💻"
            ikb.row(
                types.InlineKeyboardButton(f"📝 {p_ico} {it['title']}", callback_data=f"adm_edit_desc:{it['id']}"),
                types.InlineKeyboardButton("🗑", callback_data=f"adm_del:{it['id']}"),
            )
        ikb.add(types.InlineKeyboardButton("⬅️ Назад", callback_data="adm_home"))
        bot.send_message(call.message.chat.id, "📦 <b>Управление файлами:</b>", reply_markup=ikb)
        return

    if data == "adm_admins":
        bot.answer_callback_query(call.id)
        admins = get_admins_list()
        lines = ["👥 <b>Администраторы:</b>\n"]
        ikb = types.InlineKeyboardMarkup()
        for a in admins:
            role_tag = "Главный" if a["role"] == "superadmin" else "Админ"
            uname = f" (@{a['username']})" if a.get("username") else ""
            fname = escape_html(a.get("first_name") or "Игрок")
            lines.append(f"• <b>{fname}</b>{uname} — <code>{a['user_id']}</code> [{role_tag}]")
            if a["role"] != "superadmin":
                ikb.add(types.InlineKeyboardButton(f"❌ Снять: {a['user_id']}", callback_data=f"adm_rem_admin:{a['user_id']}"))

        ikb.add(types.InlineKeyboardButton("➕ Выдать админку", callback_data="adm_grant_admin"))
        ikb.add(types.InlineKeyboardButton("⬅️ Назад", callback_data="adm_home"))
        bot.send_message(call.message.chat.id, "\n".join(lines), reply_markup=ikb)
        return

    if data == "adm_grant_admin":
        bot.answer_callback_query(call.id)
        admin_states[user_id] = "grant_admin"
        ikb = types.InlineKeyboardMarkup()
        ikb.add(types.InlineKeyboardButton("❌ Отмена", callback_data="adm_admins"))
        bot.send_message(
            call.message.chat.id,
            "➕ Отправь <b>@username</b> игрока, его числовой ID или перешли его сообщение сюда:",
            reply_markup=ikb,
        )
        return

    if data.startswith("adm_rem_admin:"):
        target_id = int(data.split(":", 1)[1])
        if remove_admin_user(target_id):
            bot.answer_callback_query(call.id, "Снято")
            bot.send_message(call.message.chat.id, f"✅ Права сняты с <code>{target_id}</code>.")
        else:
            bot.answer_callback_query(call.id, "Нельзя снять Главного Админа", show_alert=True)
        return

    if data == "adm_stats":
        bot.answer_callback_query(call.id)
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) AS cnt FROM users")
        users_cnt = cur.fetchone()["cnt"]
        cur.execute("SELECT COUNT(*) AS cnt FROM items")
        packs_cnt = cur.fetchone()["cnt"]
        cur.execute("SELECT COALESCE(SUM(downloads), 0) AS s FROM items")
        dl_cnt = cur.fetchone()["s"]
        cur.execute("SELECT COUNT(*) AS cnt FROM ratings")
        ratings_cnt = cur.fetchone()["cnt"]
        conn.close()

        bot.send_message(
            call.message.chat.id,
            "📊 <b>Статистика xtys:</b>\n\n"
            f"• Пользователей в боте: <b>{users_cnt}</b>\n"
            f"• Файлов в каталоге: <b>{packs_cnt}</b>\n"
            f"• Скачиваний: <b>{dl_cnt}</b>\n"
            f"• Оценок (★): <b>{ratings_cnt}</b>",
        )
        return

    if data == "adm_broadcast":
        bot.answer_callback_query(call.id)
        admin_states[user_id] = "broadcast_wait"
        ikb = types.InlineKeyboardMarkup()
        ikb.add(types.InlineKeyboardButton("❌ Отмена", callback_data="adm_home"))
        bot.send_message(call.message.chat.id, "📨 Отправь текст или фото для рассылки:", reply_markup=ikb)
        return

    if data == "adm_bc_send":
        draft = broadcast_drafts.pop(user_id, None)
        admin_states.pop(user_id, None)
        if not draft:
            return
        bot.answer_callback_query(call.id, "Отправляю...")
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT user_id FROM users")
        all_users = [r["user_id"] for r in cur.fetchall()]
        conn.close()

        sent, failed = 0, 0
        for uid in all_users:
            try:
                if draft.get("photo_file_id"):
                    bot.send_photo(uid, draft["photo_file_id"], caption=draft.get("text") or "")
                else:
                    bot.send_message(uid, draft.get("text") or "")
                sent += 1
            except Exception:
                failed += 1
            time.sleep(0.05)

        bot.send_message(call.message.chat.id, f"✅ Доставлено: <b>{sent}</b>, ошибок: <b>{failed}</b>.")
        return


# ==========================================
#   ОБРАБОТЧИК ТЕКСТОВЫХ СООБЩЕНИЙ
# ==========================================
@bot.message_handler(content_types=["text"])
def on_text(message):
    register_user(message.from_user)
    user_id = message.from_user.id
    chat_id = message.chat.id
    text = (message.text or "").strip()
    state = admin_states.get(user_id)

    if is_admin(user_id) and state:
        if state == "set_support":
            clean = text.strip()
            if clean.lower() in ("off", "удалить", "none"):
                set_setting("support_url", "")
                admin_states.pop(user_id, None)
                bot.send_message(chat_id, "✅ Ссылка на поддержку сброшена.")
                return
            if clean.startswith("@"):
                clean = f"https://t.me/{clean.lstrip('@')}"
            elif not clean.startswith("http") and not clean.startswith("tg://"):
                clean = f"https://t.me/{clean.lstrip('@')}"
            set_setting("support_url", clean)
            admin_states.pop(user_id, None)
            bot.send_message(chat_id, f"✅ Аккаунт поддержки обновлён: <code>{escape_html(clean)}</code>")
            return

        if state == "upload_enter_desc":
            finalize_admin_upload_with_description(chat_id, user_id, text)
            return

        if state == "add_channel":
            ch_plat = (channel_drafts.get(user_id) or {}).get("platform", "all")
            chat_ref = None
            invite_url = ""
            ch_title = ""

            if message.forward_from_chat and message.forward_from_chat.type == "channel":
                fchat = message.forward_from_chat
                chat_ref = str(fchat.id)
                ch_title = fchat.title or "Канал"
                if fchat.username:
                    invite_url = f"https://t.me/{fchat.username}"
                else:
                    try:
                        invite_url = bot.export_chat_invite_link(fchat.id)
                    except Exception:
                        bot.send_message(
                            chat_id,
                            f"⚠️ Для закрытого канала укажи ID и ссылку:\n<code>{fchat.id} https://t.me/+ссылка</code>",
                        )
                        return
            else:
                parts = text.split()
                if not parts:
                    return
                raw_target = parts[0]
                if raw_target.startswith("https://t.me/"):
                    uname = raw_target.split("https://t.me/")[-1].strip("/")
                    if not uname.startswith("+"):
                        raw_target = "@" + uname

                chat_ref = raw_target
                if len(parts) >= 2 and parts[1].startswith("http"):
                    invite_url = parts[1]
                elif str(chat_ref).startswith("@"):
                    invite_url = f"https://t.me/{str(chat_ref).lstrip('@')}"

                try:
                    info = bot.get_chat(int(chat_ref) if str(chat_ref).lstrip("-").isdigit() else chat_ref)
                    ch_title = info.title or str(chat_ref)
                    if not invite_url:
                        if info.username:
                            invite_url = f"https://t.me/{info.username}"
                        else:
                            invite_url = bot.export_chat_invite_link(info.id)
                except Exception as e:
                    if not invite_url:
                        bot.send_message(
                            chat_id,
                            f"⚠️ Не удалось получить канал ({e}). Добавь бота в админы канала и отправь <code>@username</code>.",
                        )
                        return
                    ch_title = str(chat_ref)

            add_required_channel(ch_plat, chat_ref, ch_title, invite_url)
            admin_states.pop(user_id, None)
            channel_drafts.pop(user_id, None)
            bot.send_message(
                chat_id,
                f"✅ Канал <b>{escape_html(ch_title)}</b> добавлен в ОП ({platform_label(ch_plat)}).",
            )
            return

        if state == "grant_admin":
            target_id = None
            if message.forward_from:
                target_id = message.forward_from.id
            elif text.isdigit():
                target_id = int(text)
            elif text.startswith("@"):
                found = find_user_by_username(text)
                if found:
                    target_id = found["user_id"]
                else:
                    bot.send_message(chat_id, "⚠️ Игрок ещё не запускал бота. Попроси его нажать /start.")
                    return

            if not target_id:
                bot.send_message(chat_id, "⚠️ Отправь @username, ID или перешли сообщение от игрока.")
                return

            add_admin_user(target_id, added_by=user_id)
            admin_states.pop(user_id, None)
            bot.send_message(chat_id, f"✅ Игрок <code>{target_id}</code> назначен администратором.")
            try:
                bot.send_message(
                    target_id,
                    "👑 Тебе выданы права администратора в <b>xtys</b> (/admin).",
                    reply_markup=get_user_reply_kb(target_id),
                )
            except Exception:
                pass
            return

        if state.startswith("edit_title:"):
            item_id = int(state.split(":", 1)[1])
            conn = get_db()
            conn.execute("UPDATE items SET title = ? WHERE id = ?", (text[:80], item_id))
            conn.commit()
            conn.close()
            admin_states.pop(user_id, None)
            bot.send_message(chat_id, f"✅ Название обновлено: <b>{escape_html(text[:80])}</b>")
            return

        if state.startswith("edit_desc:"):
            item_id = int(state.split(":", 1)[1])
            conn = get_db()
            conn.execute("UPDATE items SET description = ? WHERE id = ?", (text[:500], item_id))
            conn.commit()
            conn.close()
            admin_states.pop(user_id, None)
            bot.send_message(chat_id, "✅ Описание обновлено.")
            return

        if state.startswith("edit_tags:"):
            item_id = int(state.split(":", 1)[1])
            conn = get_db()
            conn.execute("UPDATE items SET tags = ? WHERE id = ?", (text[:120], item_id))
            conn.commit()
            conn.close()
            admin_states.pop(user_id, None)
            bot.send_message(chat_id, "✅ Категории обновлены.")
            return

        if state == "broadcast_wait":
            broadcast_drafts[user_id] = {"text": text}
            ikb = types.InlineKeyboardMarkup()
            ikb.row(
                types.InlineKeyboardButton("✅ Отправить", callback_data="adm_bc_send"),
                types.InlineKeyboardButton("❌ Отмена", callback_data="adm_home"),
            )
            bot.send_message(chat_id, f"Отправить рассылку?\n\n{escape_html(text)}", reply_markup=ikb)
            return

    # --- КНОПКИ ПОЛЬЗОВАТЕЛЬСКОГО МЕНЮ ---
    if text == "👑 Админ-панель":
        show_admin_panel(chat_id, user_id)
        return

    if text == "📖 Поддержка":
        send_support_message(chat_id)
        return

    if text in ("⚙️ Конфиги", "🎨 Ресурспаки", "⚔️ Моды"):
        cat = "cfg" if "Конфиги" in text else ("rp" if "Ресурспаки" in text else "mod")
        ikb = types.InlineKeyboardMarkup()
        ikb.row(
            types.InlineKeyboardButton("📱 На телефон", callback_data=f"browse:mobile:{cat}"),
            types.InlineKeyboardButton("💻 Компьютер", callback_data=f"browse:pc:{cat}"),
        )
        ikb.add(types.InlineKeyboardButton("🟩 Показать все", callback_data=f"browse:all:{cat}"))
        bot.send_message(chat_id, f"<b>{text}</b> — выбери издание:", reply_markup=ikb)
        return

    if text in ("📱 На телефон", "💻 Компьютер"):
        plat = "mobile" if "телефон" in text else "pc"
        ikb = types.InlineKeyboardMarkup()
        ikb.row(
            types.InlineKeyboardButton("⚙️ Конфиги", callback_data=f"browse:{plat}:cfg"),
            types.InlineKeyboardButton("🎨 Ресурспаки", callback_data=f"browse:{plat}:rp"),
            types.InlineKeyboardButton("⚔️ Моды", callback_data=f"browse:{plat}:mod"),
        )
        bot.send_message(chat_id, f"<b>{text}</b> — выбери раздел:", reply_markup=ikb)
        return

    send_webapp_button(chat_id)


# ==========================================
#   ТОЧКА ВХОДА
# ==========================================
def main():
    init_db()
    start_local_webserver()
    me = establish_telegram_connection()
    setup_https_tunnel()
    print("[*] Поднимаю HTTPS-канал для виртуальной панели (ожидание до 8 сек)...")
    tunnel_ready_event.wait(timeout=12.0)

    try:
        bot.remove_webhook()
    except Exception:
        pass

    try:
        bot.set_my_commands([
            types.BotCommand("start", "Открыть панель"),
            types.BotCommand("admin", "👑 Командный блок (/admin)"),
        ])
    except Exception:
        pass

    print("==================================================")
    print(f"  [OK] Бот xtys (@{me.username}) запущен!")
    print(f"  [OK] Порт: {LOCAL_PORT}")
    print("==================================================")

    while True:
        try:
            bot.infinity_polling(skip_pending=True, timeout=30, long_polling_timeout=25)
        except KeyboardInterrupt:
            raise
        except Exception as e:
            err_text = str(e)
            if "409" in err_text or "Conflict" in err_text:
                print("\n[ОШИБКА] Этот бот уже запущен в другом окне!")
                break
            time.sleep(5)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nБот остановлен.")
    except Exception:
        traceback.print_exc()
    finally:
        input("\nНажмите Enter, чтобы закрыть окно...")
