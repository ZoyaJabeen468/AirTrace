select
    city_code,
    city_name,
    city_name_ur,
    province,
    city_lat as lat,
    city_lon as lon
from {{ source('silver', 'cities') }}
