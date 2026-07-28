from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.schemas.schemas import DistrictsGeoJSON, GeoLookupOut, JurisdictionOut
from app.services.geo import districts_geojson, lookup_pincode

router = APIRouter(prefix="/api/geo", tags=["geo"])


@router.get("/districts/geojson", response_model=DistrictsGeoJSON)
def get_districts_geojson(db: Session = Depends(get_db)):
    return districts_geojson(db)


@router.get("/pincode/{pincode}", response_model=GeoLookupOut)
def get_pincode(pincode: str, db: Session = Depends(get_db)):
    result = lookup_pincode(db, pincode)
    if result is None:
        raise HTTPException(status_code=404, detail="PIN code not found in the geo-mapping table")
    return GeoLookupOut(
        pincode=result["pincode"],
        district_name=result["district_name"],
        state_name=result["state_name"],
        jurisdiction=JurisdictionOut.model_validate(result["jurisdiction"]),
        officials=result["officials"],
    )
