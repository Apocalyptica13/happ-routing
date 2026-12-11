# RoscomVPN и свои списки для Happ через 3x-ui

GitHub Actions декодирует RoscomVPN DEFAULT.DEEPLINK и добавляет твои домены. В local.json уже указаны 4pda.to и habr.com для прокси. 3x-ui скачивает готовый JSON и передаёт профиль в обычных подписках Happ. Домен, порт, путь и ID существующих подписок менять не нужно.

## 1. Создай репозиторий

На GitHub создай отдельный публичный репозиторий, например happ-routing, с веткой main. Распакуй архив и добавь в корень репозитория local.json, build.py и .github/workflows/update-routing.yml. Папка .github может быть скрыта. При добавлении через веб-интерфейс можно создать workflow через Add file → Create new file, введя полный путь .github/workflows/update-routing.yml в поле имени.

В репозиторий загружаются только файлы маршрутизации. Публичный raw URL позволяет панели читать профиль без авторизации. UUID, ссылки на VPN-подписки и токены в репозиторий не добавляй.

## 2. Проверь свои домены

Отредактируй local.json и сохрани в main. Пример:

```json
{
  "Name": "Artem VPN Routing",
  "DirectSites": [],
  "ProxySites": ["domain:4pda.to", "domain:habr.com"],
  "BlockSites": []
}
```

- DirectSites — напрямую с устройства.
- ProxySites — через VPN.
- BlockSites — блокировка.

domain: включает сам домен и его поддомены. full: совпадает только с указанным именем. Можно написать домен без префикса. Он получит domain:.

Если одинаковое явное правило уже есть в другом списке RoscomVPN, генератор перенесёт его в твой список. В стандартном профиле действует порядок Block → Proxy → Direct. Если сайт попадает в более приоритетную категорию geosite, простое добавление в DirectSites не переопределит эту категорию. После первого подключения оставляй Name прежним, чтобы Happ мог обновлять тот же профиль.

## 3. Дождись первого файла

Открой Actions → Update Happ routing. Workflow запускается при добавлении файлов в main, а также вручную через Run workflow → main. После зелёного запуска в ветке main появится dist/happ-routing.json. Если результат совпадает с уже опубликованным, отдельного коммита не будет.

Открой dist/happ-routing.json и нажми Raw. Скопируй адрес. Пример:

    https://raw.githubusercontent.com/OWNER/happ-routing/main/dist/happ-routing.json

Оставляй main в URL. При каждом коммите меняется содержимое файла, адрес остаётся тем же.

## 4. Настрой 3x-ui

В 3x-ui v3.7.0 или новее открой Настройки → Подписка → Happ. Включи маршрутизацию и вставь Raw URL в существующее поле правил маршрутизации Happ. Сохрани. При наличии поля интервала обновления подписки можно указать 24 часа.

После того как панель скачает профиль, в ответе существующей ссылки подписки появится Routing с happ://routing/onadd/… . 3x-ui кэширует профиль, поэтому новая версия может появиться не сразу. Проверь вручную через GET, не публикуя сам URL подписки:

```bash
curl -fsS -A 'Happ' -D - -o /dev/null 'ТВОЯ_ССЫЛКА_ПОДПИСКИ' |
  awk 'tolower($0) ~ /^routing:/ {print substr($0, 1, 32) "..."}
       tolower($0) ~ /^profile-update-interval:/ {print}'
```

Если используешь отдельный формат Xray JSON подписки, проверь его собственное поле профиля маршрутизации. В новых версиях 3x-ui оно называется subJsonRoutingRules и тоже поддерживает HTTPS-источник. Для обычной подписки оставь URL только в поле Happ.

## 5. Проверь на своём устройстве

Вручную обнови существующую подписку в Happ. Проверь имя профиля и сайт из списка. Если Happ уже подключён, переподключись, чтобы применились новые правила.

После правок local.json GitHub запускает сборку автоматически. Ежедневная проверка RoscomVPN стартует около 02:23 UTC. Если источник недоступен или файл не проходит проверку, опубликованная версия остаётся прежней. Сам Happ получает правила при обновлении подписки. Для геофайлов у Happ отдельное ограничение по частоте обновления. GitHub может отключить расписание публичного репозитория после 60 дней без активности.

Источники: [RoscomVPN DEFAULT.DEEPLINK](https://raw.githubusercontent.com/hydraponique/roscomvpn-routing/refs/heads/main/HAPP/DEFAULT.DEEPLINK), [удалённые профили 3x-ui](https://github.com/MHSanaei/3x-ui/pull/6168), [документация Happ](https://github.com/HappDev/happ_su/blob/main/dev-docs/routing.md), [расписание GitHub Actions](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule).
