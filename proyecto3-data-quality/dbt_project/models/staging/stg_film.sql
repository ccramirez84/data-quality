select
    cast(film_id as integer)            as film_id,
    trim(title)                          as title,
    cast(release_year as integer)        as release_year,
    cast(rental_duration as integer)     as rental_duration_days_allowed,
    cast(rental_rate as decimal(10,2))   as rental_rate,
    cast(replacement_cost as decimal(10,2)) as replacement_cost,
    rating,
    cast(length as integer)              as length_minutes

from raw.film
