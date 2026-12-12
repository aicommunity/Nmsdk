#pragma once
#include "TimeLearnerJobSupport.h"
#include "../../Rdk/Core/Utilities/Recording/AddressedDiagnostics.h"
#include <type_traits>

namespace NmsdkWorker {
inline std::vector<RDK::Recording::DiagnosticNumericSource> ResolveDiagnosticSources(
    const RDK::UEPtr<RDK::UContainer>& root,const std::vector<QString>& addresses,std::size_t maximumMetadataBytes) {
    using namespace RDK;using namespace RDK::Recording;
    std::vector<DiagnosticNumericSource> result;std::size_t metadataBytes=0;
    for(const auto& address:addresses) {
        Require(address.startsWith("$.") && address.size()>2 && !address.contains('/') &&
            !address.contains("..") && !address.endsWith('.'),"diagnostic_component_address");
        const auto parts=address.mid(2).split('.');auto node=root;
        for(const auto& part:parts) {
            Require(!part.isEmpty(),"diagnostic_component_address");
            node=node->GetComponent(part.toStdString(),true);Require(bool(node),"diagnostic_component_missing");
        }
        std::size_t supported=0;
        for(const auto& item:node->GetPropertiesList()) {
            const auto property=item.second.Property;
            if(!(property->GetType() & (ptParameter|ptState|ptOutput|ptInput)))continue;
            DiagnosticNumericSource source;source.path=address+":"+QString::fromStdString(item.first);
            // Owning the actual component keeps borrowed properties alive until
            // the next observation rebind. GetData is read-only; no Calculate.
            const auto scalar=[&](auto* value) {
                using T=std::decay_t<decltype(value->GetData())>;
                source.shape=[] {return std::optional<std::vector<std::uint64_t>>(std::vector<std::uint64_t>{});};
                if constexpr(std::is_same_v<T,double>)source.real=[node,value](std::size_t){return value->GetData();};
                else {source.type=ValueType::Int32;source.integer=[node,value](std::size_t){return std::int32_t(value->GetData());};}
            };
            const auto matrix=[&](auto* value) {
                using T=std::decay_t<decltype(value->GetData()(0,0))>;
                source.shape=[node,value]()->std::optional<std::vector<std::uint64_t>> {
                    const auto& m=value->GetData();if(m.GetRows()<=0 || m.GetCols()<=0)return {};
                    return std::vector<std::uint64_t>{std::uint64_t(m.GetRows()),std::uint64_t(m.GetCols())};
                };
                if constexpr(std::is_same_v<T,double>)source.real=[node,value](std::size_t i) {
                    const auto& m=value->GetData();return m(int(i/std::size_t(m.GetCols())),int(i%std::size_t(m.GetCols())));
                };
                else {source.type=ValueType::Int32;source.integer=[node,value](std::size_t i) {
                    const auto& m=value->GetData();return std::int32_t(m(int(i/std::size_t(m.GetCols())),int(i%std::size_t(m.GetCols()))));
                };}
            };
            if(auto* value=dynamic_cast<const UVBaseDataProperty<double>*>(property.Get()))scalar(value);
            else if(auto* value=dynamic_cast<const UVBaseDataProperty<int>*>(property.Get()))scalar(value);
            else if(auto* value=dynamic_cast<const UVBaseDataProperty<bool>*>(property.Get()))scalar(value);
            else if(auto* value=dynamic_cast<const UVBaseDataProperty<MDMatrix<double>>*>(property.Get()))matrix(value);
            else if(auto* value=dynamic_cast<const UVBaseDataProperty<MDMatrix<int>>*>(property.Get()))matrix(value);
            else {
                source.unavailableReason="unsupported_native_property_type";
                source.shape=[]()->std::optional<std::vector<std::uint64_t>>{return {};};
            }
            if(source.unavailableReason.isEmpty())++supported;
            Require(source.path.toUtf8().size()<=4096 && result.size()<256,"diagnostic_numeric_property_budget");
            metadataBytes+=256+4*std::size_t(source.path.toUtf8().size());
            Require(metadataBytes<=maximumMetadataBytes,"diagnostic_source_metadata_budget");
            result.push_back(std::move(source));
        }
        Require(supported!=0,"diagnostic_component_has_no_supported_numeric_fields");
    }
    return result;
}
}
