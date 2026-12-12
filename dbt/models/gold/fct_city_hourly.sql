select
    *,
    {{ pm25_category('pm25') }} as pm25_category
from {{ ref('int_city_hourly') }}
