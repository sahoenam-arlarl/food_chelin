# 푸드슐랭 맛집 카드 제작 순서
지역(한국 시간): 09:00 부산, 11:30 경기, 17:00 서울. 인스타그램 @food_chelin.

1. `python3 sense.py`로 다음 → 시그널 → 구글 트렌드 순위를 읽는다. 여러 음식이 있으면 다음 순위를 우선하고, 사건·사고나 인물 때문에 오른 검색어는 제외한다. 사전에 없는 음식도 순위 목록을 직접 보고 찾는다.
2. 음식 검색어가 없으면 그 계절·지역에 맞는 메뉴를 고르고 data.json에 `"label": "오늘의 메뉴"`를 넣는다. 인기 검색어라고 쓰지 않는다. 최근 7일에 쓴 메뉴는 피한다.
3. 그 지역의 해당 메뉴 맛집 3곳을 웹에서 찾는다. 최근 기사나 공식 안내로 상호, 주소, 영업시간, 현재 영업 여부를 확인하고, 확인되지 않은 내용은 싣지 않는다. 문구는 새로 쓰고, 남의 사진은 쓰지 않는다. 출처를 마지막 장에 적는다.
4. `output/YYYY-MM-DD-지역/data.json`을 samples/busan/data.json 형식으로 쓰되 `sample`은 뺀다. headline은 한 줄 7자, point는 한 줄 10자 안팎.
5. `python3 render.py <data.json> <같은 폴더>` 실행 후 카드 5장을 눈으로 확인한다. 로고와 @food_chelin은 모든 장에 자동으로 들어간다.

## 인스타그램 발행 (Meta 공식 API)
저장소는 공개여야 한다(Meta가 이미지 주소로 카드를 가져간다). Secrets에 `FOOD_CHELIN_IG_ACCESS_TOKEN`이 필요하고, 값은 채팅에 적지 않는다. 연결 확인은 Actions > check-token.
결과를 `posts/YYYY-MM-DD-busan|gyeonggi|seoul/`에 card-*.jpg, data.json, caption.txt로 넣어 main에 푸시하면 publish가 정시(09:00, 11:30, 17:00)에 올린다. 정시 45분 전부터 2시간 뒤까지만 발행한다.
